"""Compare two CoinGecko-compatible Solana pool snapshots."""
import argparse
import json
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path


def parse_snapshot(path):
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    captured_at = datetime.fromisoformat(payload["captured_at"])
    if captured_at.utcoffset() is None:
        raise ValueError("captured_at must include a timezone")
    if payload["source"] not in {"synthetic", "coingecko"}:
        raise ValueError("source must be synthetic or coingecko")
    pools = {}
    for row in payload["data"]:
        pool_id = row["id"]
        if row["type"] != "pool" or not pool_id.startswith("solana_"):
            raise ValueError(f"not a Solana pool: {pool_id}")
        if pool_id in pools:
            raise ValueError(f"duplicate pool: {pool_id}")
        attributes = row["attributes"]
        reserve = attributes.get("reserve_in_usd")
        if reserve is not None:
            reserve = Decimal(str(reserve))
            if not reserve.is_finite() or reserve < 0:
                raise ValueError(f"invalid reserve: {pool_id}")
        pools[pool_id] = (attributes["name"], reserve)
    return captured_at, payload["source"], pools


def build_report(before, after, threshold):
    before_time, before_source, old = before
    after_time, after_source, new = after
    if before_source != after_source:
        raise ValueError("snapshots must use the same source")
    if after_time <= before_time:
        raise ValueError("latest snapshot must follow the baseline")
    if not threshold.is_finite() or threshold <= 0:
        raise ValueError("threshold must be finite and positive")

    results = []
    for pool_id in old.keys() | new.keys():
        _, baseline = old.get(pool_id, (None, None))
        name, current = new.get(pool_id, old.get(pool_id))
        if pool_id not in new:
            current = None
        change = None
        if pool_id not in old:
            status = "新增观测"
        elif pool_id not in new:
            status = "本次未观测"
        elif baseline is None or current is None:
            status = "储备数据缺失"
        elif baseline == 0:
            status = "基线为零"
        else:
            change = (current - baseline) * 100 / baseline
            status = "下降预警" if change <= -threshold else "未达下降阈值"
        results.append((change, pool_id, name, baseline, current, status))

    return sorted(results, key=lambda row: (row[0] is None, row[0] or 0, row[1]))


def render_report(before, after, threshold):
    rows = build_report(before, after, threshold)
    source = "模拟数据" if before[1] == "synthetic" else "CoinGecko 数据快照"
    alert_count = sum(row[-1] == "下降预警" for row in rows)
    lines = [
        "# Solana 交易池流动性变化报告",
        "",
        f"数据来源：{source}。区间：{before[0].isoformat()} 至 {after[0].isoformat()}。",
        f"下降阈值：{threshold:g}%。预警：{alert_count} 个池。",
        "",
        "美元计价储备会受代币价格影响。快照只能显示储备估值变化，无法单凭此判断撤资。",
        "",
        "| 池 | 基线储备 | 最新储备 | 变化 | 判定 |",
        "| --- | ---: | ---: | ---: | --- |",
    ]
    for change, pool_id, name, baseline, current, status in rows:
        display_name = " ".join(name.split()).replace("|", "｜")
        amounts = ["—" if value is None else f"${value:,.2f}" for value in (baseline, current)]
        percent = "—" if change is None else f"{change:+.2f}%"
        lines.append(f"| {display_name} ({pool_id}) | {amounts[0]} | {amounts[1]} | {percent} | {status} |")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline")
    parser.add_argument("latest")
    parser.add_argument("--threshold", type=Decimal, default=Decimal("30"))
    args = parser.parse_args()
    try:
        print(render_report(parse_snapshot(args.baseline), parse_snapshot(args.latest), args.threshold))
    except (ValueError, KeyError, TypeError, InvalidOperation, OSError) as exc:
        parser.exit(2, f"Input error: {exc}\n")


if __name__ == "__main__":
    main()
