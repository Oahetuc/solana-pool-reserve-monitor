# Solana Pool Reserve Monitor

Compare USD reserves for the same Solana pools across two observations. Open [the English demo](demo-en.html) or [the Chinese demo](demo.html) locally. Both include two recorded CoinGecko snapshots and a labeled synthetic dataset for testing alerts.

## Run

Requires Python 3.9 or later. No packages or API key are needed to replay the included data.

```sh
python3 build_demo.py
python3 liquidity_report.py live-baseline.json live-latest.json
```

For a new capture, set `COINGECKO_API_KEY` privately in your environment and pass the same Solana pool addresses to the collector at two different times.

```sh
POOL=Czfq3xZZDmsdGdUyrNLtRhGc47cXcZtLG4crryfu44zE
python3 capture_pools.py "$POOL" > before.json
# Repeat after the intended observation interval.
python3 capture_pools.py "$POOL" > after.json
python3 liquidity_report.py before.json after.json --threshold 30
```

## Data and limits

The collector reads `reserve_in_usd` for each address from the [CoinGecko Solana pool endpoint](https://docs.coingecko.com/reference/pool-address). The report matches pools by their IDs. Missing observations, missing reserves, and zero baselines have separate statuses.

The two live captures on December 4, 2026 were about 11 seconds apart. Orca SOL/USDC moved by −0.10% and WOJAK/SOL was unchanged. This short window exercises collection and comparison. The synthetic dataset demonstrates what happens when a pool crosses the alert threshold. USD reserves can fall when token prices fall, so a reserve decline alone does not establish a withdrawal.

The collector, comparison report, and demo were built during Long Tail on December 4, 2026.

## Screenshots

![Recorded CoinGecko snapshots for two pools](demo-shot-1.png)

![Synthetic dataset showing two alerts at a 30% threshold](demo-shot-2.png)
