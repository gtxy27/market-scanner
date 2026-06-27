#!/usr/bin/env python3
"""Binance full-market scanner — movers, volume leaders, range breakouts.

Pulls the 24h ticker for every Binance spot pair in one request and surfaces
what's actually moving: top gainers / losers, volume leaders, and symbols
trading near the top/bottom of their 24h range. Useful as the first stage of a
screening or alerting pipeline.

Highlights
----------
* **One snapshot, whole market** — a single `/ticker/24hr` call covers all pairs.
* **Configurable filters** — quote asset, minimum 24h quote volume, result count.
* **No noise** — illiquid micro-caps filtered out by a volume floor by default.
* **Zero dependencies** — standard library only (`urllib` + `json`).
* **Pipeable** — human table to stdout, or `--json` for downstream tooling /
  a Telegram alerter / a dashboard.

Usage
-----
    # Top USDT movers with at least $5M 24h volume
    python binance_market_scanner.py --quote USDT --min-volume 5000000 --top 10

    # Machine-readable output for an alerting pipeline
    python binance_market_scanner.py --quote USDT --min-volume 20000000 --json
"""
from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request

HOSTS = ("https://data-api.binance.vision", "https://api.binance.com")
TICKER_PATH = "/api/v3/ticker/24hr"


def fetch_tickers(timeout: int = 25) -> list[dict]:
    last_err: Exception | None = None
    for host in HOSTS:
        try:
            req = urllib.request.Request(f"{host}{TICKER_PATH}",
                                         headers={"User-Agent": "market-scanner/1.0"})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read())
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, json.JSONDecodeError) as exc:
            last_err = exc
    raise RuntimeError(f"failed to fetch tickers: {last_err}")


def screen(tickers: list[dict], quote: str, min_volume: float) -> list[dict]:
    """Normalize and filter to liquid pairs of the chosen quote asset."""
    out = []
    for t in tickers:
        sym = t.get("symbol", "")
        if quote and not sym.endswith(quote):
            continue
        try:
            qv = float(t["quoteVolume"])
            if qv < min_volume:
                continue
            last = float(t["lastPrice"])
            hi, lo = float(t["highPrice"]), float(t["lowPrice"])
            rng = (last - lo) / (hi - lo) if hi > lo else 0.5  # 0 = at low, 1 = at high
            out.append({
                "symbol": sym,
                "change_pct": float(t["priceChangePercent"]),
                "quote_volume": qv,
                "last": last,
                "range_pos": rng,
            })
        except (KeyError, ValueError):
            continue
    return out


def print_table(title: str, rows: list[dict]) -> None:
    print(f"\n{title}")
    print(f"  {'symbol':14} {'chg%':>8} {'24h vol':>14} {'range':>7}")
    print("  " + "-" * 46)
    for r in rows:
        vol = f"${r['quote_volume'] / 1e6:,.1f}M"
        rng = "high" if r["range_pos"] > 0.8 else "low" if r["range_pos"] < 0.2 else f"{r['range_pos']*100:.0f}%"
        print(f"  {r['symbol']:14} {r['change_pct']:+8.2f} {vol:>14} {rng:>7}")


def main() -> None:
    p = argparse.ArgumentParser(description="Binance full-market scanner (movers / volume / range).")
    p.add_argument("--quote", default="USDT", help="quote asset filter, e.g. USDT (blank = all)")
    p.add_argument("--min-volume", type=float, default=5_000_000, help="min 24h quote volume floor")
    p.add_argument("--top", type=int, default=10, help="rows per list")
    p.add_argument("--json", action="store_true", help="emit JSON instead of tables")
    args = p.parse_args()

    pairs = screen(fetch_tickers(), args.quote.upper(), args.min_volume)
    if not pairs:
        print("No pairs matched the filters.", file=sys.stderr)
        sys.exit(1)

    gainers = sorted(pairs, key=lambda r: r["change_pct"], reverse=True)[: args.top]
    losers = sorted(pairs, key=lambda r: r["change_pct"])[: args.top]
    volume = sorted(pairs, key=lambda r: r["quote_volume"], reverse=True)[: args.top]
    near_high = [r for r in sorted(pairs, key=lambda r: r["change_pct"], reverse=True) if r["range_pos"] > 0.9][: args.top]

    if args.json:
        print(json.dumps({"scanned": len(pairs), "gainers": gainers, "losers": losers,
                          "volume_leaders": volume, "near_24h_high": near_high}, indent=2))
        return

    print(f"Scanned {len(pairs)} {args.quote.upper()} pairs (>= ${args.min_volume/1e6:.0f}M 24h volume)")
    print_table(f"Top {args.top} gainers", gainers)
    print_table(f"Top {args.top} losers", losers)
    print_table(f"Volume leaders", volume)
    if near_high:
        print_table("Breaking toward 24h highs", near_high)


if __name__ == "__main__":
    main()
