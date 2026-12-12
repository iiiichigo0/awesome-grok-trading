#!/usr/bin/env python3
"""Backtest 5: Cross-Sectional CT Narrative Velocity Rotation (`bt_narrative_rotation.py`)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backtests.engine import BacktestMetrics, rolling_mean, run_backtest
from core.market_data import OHLCVBar, generate_synthetic_series


def execute(seed: int = 505) -> BacktestMetrics:
    """Simulates a 4-sector narrative rotation portfolio (long top velocity-quality leader)."""
    sectors = [
        generate_synthetic_series(750, seed=seed + i * 17, drift_per_bar=0.0003 + i * 0.00015)
        for i in range(4)
    ]

    # Build a synthetic blended leader-nav series with strict lag=1 sector selection
    n = len(sectors[0])
    synthetic_portfolio_bars: list[OHLCVBar] = []
    nav = 100.0
    for t in range(n):
        if t < 25:
            bar_ret = 0.0
            avg_fund = 0.0
        else:
            # Score each sector strictly using data up to t-1 (no lookahead!)
            scores = []
            for s in sectors:
                mom_14 = (s[t - 1].close / max(s[t - 15].close, 1e-9)) - 1.0
                # Penalize crowded blow-off sentiment (>0.80), reward accelerating velocity
                crowd_penalty = -0.35 if s[t - 1].x_sentiment > 0.80 else 0.0
                score = mom_14 * 4.0 + (s[t - 1].x_velocity - 1.0) * 0.25 + crowd_penalty
                scores.append(score)
            best_idx = max(range(len(scores)), key=lambda idx: scores[idx])
            best = sectors[best_idx]
            bar_ret = (best[t].close / max(best[t - 1].close, 1e-9)) - 1.0
            avg_fund = best[t].funding_8h
        prev_nav = nav
        nav *= max(0.2, 1.0 + bar_ret)
        synthetic_portfolio_bars.append(
            OHLCVBar(
                idx=t,
                open=prev_nav,
                high=max(prev_nav, nav),
                low=min(prev_nav, nav),
                close=nav,
                volume=5_000_000.0,
                funding_8h=avg_fund,
            )
        )

    def regime_filter(bars: list[OHLCVBar]) -> list[float]:
        closes = [b.close for b in bars]
        return [
            0.0 if t < 30 else (1.0 if closes[t] >= rolling_mean(closes, t, 30) * 0.98 else 0.25)
            for t in range(len(bars))
        ]

    return run_backtest("CT Narrative Sector Rotation", synthetic_portfolio_bars, regime_filter)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--synthetic", action="store_true")
    p.parse_args()
    print(execute())


if __name__ == "__main__":
    main()
