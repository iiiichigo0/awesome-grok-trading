#!/usr/bin/env python3
"""Backtest 2: X Catalyst Event Momentum + Half-Life Decay Exit (`bt_x_catalyst_momentum.py`)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backtests.engine import BacktestMetrics, load_csv_ohlcv, rolling_mean, run_backtest
from core.market_data import OHLCVBar, generate_synthetic_series


def x_catalyst_weights(bars: list[OHLCVBar]) -> list[float]:
    closes = [b.close for b in bars]
    weights: list[float] = []
    pos = 0.0
    decay = 0

    for t, b in enumerate(bars):
        if t < 20:
            weights.append(0.0)
            continue
        sma20 = rolling_mean(closes, t, 20)
        bar_ret = (b.close / max(bars[t - 1].close, 1e-9)) - 1.0

        # Fresh high-velocity X catalyst aligned with breakout, before sentiment reaches blow-off (>0.75)
        if b.x_velocity >= 2.2 and 0.10 <= b.x_sentiment <= 0.72 and bar_ret > 0.015 and b.close > sma20:
            pos = 1.0
            decay = 5
        elif b.x_velocity >= 2.4 and b.x_sentiment <= -0.35 and bar_ret < -0.02 and b.close < sma20:
            pos = -0.8
            decay = 4
        elif decay > 0:
            decay -= 1
            pos *= 0.80  # exponential alpha half-life decay
            if decay == 0:
                pos = 0.0
        weights.append(round(pos, 4))
    return weights


def execute(csv_path: str | None = None, seed: int = 202) -> BacktestMetrics:
    bars = load_csv_ohlcv(csv_path) if csv_path else generate_synthetic_series(750, seed=seed)
    return run_backtest("X Catalyst Momentum + Decay", bars, x_catalyst_weights)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--csv", default=None)
    p.add_argument("--synthetic", action="store_true")
    args = p.parse_args()
    print(execute(None if args.synthetic else args.csv))


if __name__ == "__main__":
    main()
