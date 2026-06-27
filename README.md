# Binance Full-Market Scanner

A small, **dependency-free** screener that pulls the 24h ticker for **every**
Binance spot pair in one request and surfaces what's actually moving — top
gainers / losers, volume leaders, and symbols breaking toward their 24h highs.
A clean first stage for a screening, alerting, or watchlist pipeline.

## What it does

| | |
|---|---|
| **Whole market, one call** | A single `/ticker/24hr` request covers all pairs — no per-symbol loop. |
| **Liquidity floor** | Filters out illiquid micro-caps via a configurable min 24h quote volume (default $5M). |
| **Multiple lenses** | Top gainers, top losers, volume leaders, and "breaking toward 24h highs". |
| **Pipeable** | Human-readable tables, or `--json` for a Telegram alerter / dashboard / downstream tooling. |
| **Zero dependencies** | Standard library only. |

## Usage

```bash
# Top USDT movers with at least $20M 24h volume
python binance_market_scanner.py --quote USDT --min-volume 20000000 --top 6

# Machine-readable output for an alerting pipeline
python binance_market_scanner.py --quote USDT --min-volume 20000000 --json
```

### Example output

```
Scanned 25 USDT pairs (>= $20M 24h volume)

Top 6 gainers
  symbol             chg%        24h vol   range
  ----------------------------------------------
  AGLDUSDT         +74.35         $22.8M     65%
  AAVEUSDT          +8.73         $52.0M    high
  SOLUSDT           +1.75        $255.0M     67%

Volume leaders
  symbol             chg%        24h vol   range
  ----------------------------------------------
  BTCUSDT           -0.42      $1,217.0M    high
  ETHUSDT           -0.11        $504.3M    high
  SOLUSDT           +1.75        $255.0M     67%
```

`range` shows where price sits in its 24h band (`high` = near the top, `low` =
near the bottom) — handy for spotting breakouts vs. dead-cat bounces.

## Extending

The `--json` output drops straight into a Telegram/Discord alert bot, a cron
job, or a web dashboard. The same pattern adds: funding-rate extremes (futures),
unusual-volume detection over time, multi-exchange coverage, or custom signal
rules. Pairs naturally with a market-data connector for historical context.

## License

MIT — see [LICENSE](LICENSE).
