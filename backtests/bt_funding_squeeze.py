#!/usr/bin/env python3
"""Backtest 1: Perp Funding Rate x X Sentiment Squeeze (`bt_funding_squeeze.py`)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backtests.engine import BacktestMetrics, load_csv_ohlcv, rolling_mean, run_backtest
from core.market_data import OHLCVBar, generate_synthetic_series


def funding_squeeze_weights(bars: list[OHLCVBar]) -> list[float]:
    closes = [b.close for b in bars]
    weights: list[float] = []
    pos = 0.0
    hold_bars = 0

    for t, b in enumerate(bars):
        if t < 30:
            weights.append(0.0)
            continue
        sma30 = rolling_mean(closes, t, 30)
        # Crowded shorts while price holds near/above trend -> long squeeze
        if b.funding_8h <= -0.00018 and b.x_sentiment <= -0.25:
            pos = 1.0
            hold_bars = 6
        # Euphoric crowded longs stretched above mean -> fade short
        elif b.funding_8h >= 0.00042 and b.x_sentiment >= 0.55 and b.close > sma30 * 1.04:
            pos = -0.75
            hold_bars = 5
        elif hold_bars > 0:
            hold_bars -= 1
            if hold_bars == 0:
                pos = 0.0
        weights.append(pos)
    return weights


def execute(csv_path: str | None = None, seed: int = 101) -> BacktestMetrics:
    bars = load_csv_ohlcv(csv_path) if csv_path else generate_synthetic_series(750, seed=seed)
    return run_backtest("Funding x X-Sentiment Squeeze", bars, funding_squeeze_weights)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--csv", default=None)
    p.add_argument("--synthetic", action="store_true")
    args = p.parse_args()
    m = execute(None if args.synthetic else args.csv)
    print(m)


if __name__ == "__main__":
    main()
