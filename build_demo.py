"""Build a self-contained HTML demo from the recorded comparison reports."""
import json
import re
from datetime import timezone, timedelta
from decimal import Decimal
from pathlib import Path

from liquidity_report import build_report, parse_snapshot

ROOT = Path(__file__).resolve().parent
SHANGHAI = timezone(timedelta(hours=8))


def dataset(baseline, latest, label):
    before, after = (parse_snapshot(ROOT / name) for name in (baseline, latest))
    return {
        "label": label,
        "times": [data[0].astimezone(SHANGHAI).isoformat(timespec="seconds") for data in (before, after)],
        "rows": [
            {
                "name": name,
                "pool": pool,
                "baseline": None if start is None else str(start),
                "latest": None if finish is None else str(finish),
                "change": None if change is None else str(change),
                "status": status,
            }
            for change, pool, name, start, finish, status in build_report(before, after, Decimal("30"))
        ],
    }


COPY = {
    'language': ('lang="zh-CN"', 'lang="en"'),
    'title': ('Solana 池储备监测', 'Solana Pool Reserve Monitor'),
    'intro': ('比较同一批交易池在两次快照中的美元储备估值，找出下降幅度最大的池。', 'Compare USD reserve valuations for the same pools and spot the largest declines.'),
    'dataset': ('数据集', 'Dataset'),
    'live_option': ('真实快照 · CoinGecko', 'Recorded snapshots · CoinGecko'),
    'sim_option': ('模拟快照 · 验证预警', 'Synthetic snapshots · Alert test'),
    'threshold': ('下降预警阈值（%）', 'Decline threshold (%)'),
    'region_label': ('交易池变化明细', 'Pool comparison details'),
    'table_label': ('Solana 交易池变化', 'Solana pool changes'),
    'pool': ('交易池', 'Pool'),
    'baseline': ('起始储备', 'Baseline'),
    'latest': ('最新储备', 'Latest'),
    'change': ('变化', 'Change'),
    'status': ('状态', 'Status'),
    'method_note': ('美元储备估值随代币价格变化。池未出现在某一份快照中时，不按储备归零处理。', 'USD reserve estimates move with token prices. Missing pools are shown separately from zero reserves.'),
    'credit_before': ('真实快照由 ', 'Recorded snapshots provided by '),
    'credit_after': (' 提供。', '.'),
    'beijing_time': (' · 北京时间 ', ' · Beijing time '),
    'time_separator': ('" 至 "', '" to "'),
    'invalid': ('阈值无效', 'Invalid threshold'),
    'alert': ('下降预警', 'Decline alert'),
    'clear': ('未触发', 'No alert'),
    'alert_count': (' 个池触发预警 · ', ' alerts · '),
    'row_count': (' 个池纳入比较', ' pools in comparison'),
    'threshold_help': ('请输入 0.01 至 100 之间的阈值。', 'Enter a threshold from 0.01 to 100.'),
}

ENGLISH_DATA_LABELS = {
    'CoinGecko 真实历史快照': 'Recorded CoinGecko snapshots',
    '模拟样例': 'Synthetic example',
    '新增观测': 'New observation',
    '本次未观测': 'Missing from latest snapshot',
    '储备数据缺失': 'Reserve unavailable',
    '基线为零': 'Zero baseline',
}


def main():
    snapshots = {
        "live": dataset("live-baseline.json", "live-latest.json", "CoinGecko 真实历史快照"),
        "simulation": dataset("baseline.json", "latest.json", "模拟样例"),
    }
    template = (ROOT / "demo-template.html").read_text(encoding="utf-8")
    placeholders = re.compile(r"%%([a-z_]+)%%")
    for language, output in enumerate(("demo.html", "demo-en.html")):
        if language == 1:
            for snapshot in snapshots.values():
                snapshot["label"] = ENGLISH_DATA_LABELS[snapshot["label"]]
                for row in snapshot["rows"]:
                    row["status"] = ENGLISH_DATA_LABELS.get(row["status"], row["status"])
        values = {name: pair[language] for name, pair in COPY.items()}
        values["snapshots"] = json.dumps(snapshots, ensure_ascii=False).replace("<", "\\u003c")
        page = placeholders.sub(lambda match: values[match[1]], template)
        (ROOT / output).write_text(page, encoding="utf-8")


if __name__ == "__main__":
    main()
