#!/usr/bin/env python3
"""Backtest 6: Rolling Z-Score Crypto Pairs Stat-Arb (`bt_pairs_stat_arb.py`)."""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backtests.engine import BacktestMetrics, rolling_mean, rolling_std, run_backtest
from core.market_data import OHLCVBar, generate_synthetic_series


def execute(seed: int = 606) -> BacktestMetrics:
    """Market-neutral spread trade between two cointegrated crypto leaders (e.g. ETH/BTC ratio)."""
    leg_a = generate_synthetic_series(750, seed=seed, start_price=100.0, drift_per_bar=0.0003)
    # Build cointegrated leg B sharing common market factor + mean-reverting idiosyncratic spread
    leg_b_bars: list[OHLCVBar] = []
    spread_state = 0.0
    import random

    rng = random.Random(seed + 1)
    for t, a in enumerate(leg_a):
        spread_state = 0.82 * spread_state + rng.gauss(0.0, 0.015)
        b_price = max(1.0, a.close * math.exp(spread_state))
        leg_b_bars.append(
            OHLCVBar(
                idx=t,
                open=b_price,
                high=b_price * 1.01,
                low=b_price * 0.99,
                close=b_price,
                volume=a.volume,
                funding_8h=a.funding_8h,
            )
        )

    # Convert log-ratio spread into tradeable ratio-price bars
    ratio_bars = [
        OHLCVBar(
            idx=t,
            open=leg_b_bars[t].close / max(leg_a[t].close, 1e-9),
            high=leg_b_bars[t].close / max(leg_a[t].close, 1e-9),
            low=leg_b_bars[t].close / max(leg_a[t].close, 1e-9),
            close=leg_b_bars[t].close / max(leg_a[t].close, 1e-9),
            volume=leg_a[t].volume,
            funding_8h=0.0,  # dollar-neutral funding roughly nets out
        )
        for t in range(len(leg_a))
    ]

    def zscore_weights(bars: list[OHLCVBar]) -> list[float]:
        log_r = [math.log(max(b.close, 1e-9)) for b in bars]
        weights: list[float] = []
        pos = 0.0
        for t in range(len(bars)):
            if t < 35:
                weights.append(0.0)
                continue
            mu = rolling_mean(log_r, t, 30)
            sd = rolling_std(log_r, t, 30)
            z = (log_r[t] - mu) / max(sd, 1e-6)
            if z > 1.8:
                pos = -1.0  # short spread (short B, long A)
            elif z < -1.8:
                pos = 1.0   # long spread (long B, short A)
            elif abs(z) < 0.35:
                pos = 0.0
            weights.append(pos)
        return weights

    return run_backtest(
        "Crypto Pairs Stat-Arb (Z-Score)",
        ratio_bars,
        zscore_weights,
        fee_bps=10.0,  # two legs traded simultaneously
        slippage_bps=6.0,
        include_funding=False,
    )


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--synthetic", action="store_true")
    p.parse_args()
    print(execute())


if __name__ == "__main__":
    main()
