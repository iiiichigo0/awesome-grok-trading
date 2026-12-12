#!/usr/bin/env python3
"""Backtest 8: Macro Regime Dual-Momentum Filter (`bt_overnight_regime_filter.py`)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backtests.engine import BacktestMetrics, load_csv_ohlcv, rolling_mean, run_backtest
from core.market_data import OHLCVBar, generate_synthetic_series


def dual_momentum_weights(bars: list[OHLCVBar]) -> list[float]:
    closes = [b.close for b in bars]
    weights: list[float] = []

    for t in range(len(bars)):
        if t < 90:
            weights.append(0.0)
            continue
        ret_30 = (closes[t] / max(closes[t - 30], 1e-9)) - 1.0
        ret_90 = (closes[t] / max(closes[t - 90], 1e-9)) - 1.0
        sma50 = rolling_mean(closes, t, 50)

        # Dual momentum: positive absolute trend + above 50-bar trend filter -> full risk-on
        if ret_30 > 0 and ret_90 > 0 and closes[t] > sma50:
            weights.append(1.0)
        elif ret_90 > 0 and closes[t] > sma50 * 0.98:
            weights.append(0.5)
        else:
            # Risk-off cash preservation during bear regimes
            weights.append(0.0)
    return weights


def execute(csv_path: str | None = None, seed: int = 808) -> BacktestMetrics:
    bars = load_csv_ohlcv(csv_path) if csv_path else generate_synthetic_series(750, seed=seed)
    return run_backtest("Macro Regime Dual-Momentum", bars, dual_momentum_weights)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--csv", default=None)
    p.add_argument("--synthetic", action="store_true")
    args = p.parse_args()
    print(execute(None if args.synthetic else args.csv))


if __name__ == "__main__":
    main()
