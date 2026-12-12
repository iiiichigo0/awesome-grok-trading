#!/usr/bin/env python3
"""Backtest 3: Multi-Horizon Crypto Trend + Volatility Targeting (`bt_crypto_trend_vol_target.py`)."""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backtests.engine import BacktestMetrics, load_csv_ohlcv, rolling_mean, rolling_std, run_backtest
from core.market_data import OHLCVBar, generate_synthetic_series


def trend_vol_target_weights(bars: list[OHLCVBar], target_ann_vol: float = 0.35) -> list[float]:
    closes = [b.close for b in bars]
    rets = [0.0] + [(closes[i] / max(closes[i - 1], 1e-9)) - 1.0 for i in range(1, len(closes))]
    weights: list[float] = []

    for t in range(len(bars)):
        if t < 60:
            weights.append(0.0)
            continue
        fast = rolling_mean(closes, t, 14)
        med = rolling_mean(closes, t, 35)
        slow = rolling_mean(closes, t, 60)

        trend_score = 0.0
        trend_score += 0.5 if closes[t] > fast else -0.5
        trend_score += 0.5 if fast > med else -0.5
        trend_score += 0.5 if med > slow else -0.5
        # Normalize to [-1, +1] and stay long-biased in strong uptrends
        raw_dir = max(-0.5, min(1.0, trend_score / 1.5))

        realized_vol = rolling_std(rets, t, 20) * math.sqrt(365.0)
        vol_scalar = min(1.5, target_ann_vol / max(realized_vol, 0.12))
        weights.append(round(raw_dir * vol_scalar, 4))
    return weights


def execute(csv_path: str | None = None, seed: int = 303) -> BacktestMetrics:
    bars = load_csv_ohlcv(csv_path) if csv_path else generate_synthetic_series(750, seed=seed)
    return run_backtest("Crypto Trend + Vol Targeting", bars, trend_vol_target_weights)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--csv", default=None)
    p.add_argument("--synthetic", action="store_true")
    args = p.parse_args()
    print(execute(None if args.synthetic else args.csv))


if __name__ == "__main__":
    main()
