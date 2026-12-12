#!/usr/bin/env python3
"""Backtest 4: Liquidation Cascade Mean Reversion (`bt_liquidation_cascade_reversion.py`)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backtests.engine import BacktestMetrics, load_csv_ohlcv, rolling_mean, run_backtest
from core.market_data import OHLCVBar, generate_synthetic_series


def cascade_reversion_weights(bars: list[OHLCVBar]) -> list[float]:
    vols = [b.volume for b in bars]
    weights: list[float] = []
    hold = 0
    pos = 0.0

    for t, b in enumerate(bars):
        if t < 20:
            weights.append(0.0)
            continue
        avg_vol = rolling_mean(vols, t, 20)
        bar_drop = (b.close / max(b.open, 1e-9)) - 1.0

        # Forced liquidation flush: sharp >4.5% red candle + volume surge + panic X sentiment
        if bar_drop <= -0.045 and b.volume >= avg_vol * 1.4 and b.x_sentiment <= -0.25:
            pos = 1.0
            hold = 2
        elif hold > 0:
            hold -= 1
            if hold == 0:
                pos = 0.0
        weights.append(pos)
    return weights


def execute(csv_path: str | None = None, seed: int = 404) -> BacktestMetrics:
    bars = load_csv_ohlcv(csv_path) if csv_path else generate_synthetic_series(750, seed=seed)
    return run_backtest("Liquidation Cascade Reversion", bars, cascade_reversion_weights)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--csv", default=None)
    p.add_argument("--synthetic", action="store_true")
    args = p.parse_args()
    print(execute(None if args.synthetic else args.csv))


if __name__ == "__main__":
    main()
