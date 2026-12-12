#!/usr/bin/env python3
"""Backtest 7: Prediction Market (Polymarket) Fractional-Kelly EV Simulator (`bt_polymarket_bayes_ev.py`)."""

from __future__ import annotations

import argparse
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backtests.engine import BacktestMetrics, run_backtest
from core.market_data import OHLCVBar


def execute(seed: int = 707) -> BacktestMetrics:
    """Simulates 400 sequential binary prediction-market bets with Grok Bayesian news edge.

    Models realistic conditions:
    - Market prices are noisy around true probability (sigma=0.06).
    - Grok x_search provides a sharper but still imperfect estimate (sigma=0.035).
    - Trade ONLY when |p_grok - p_mkt| >= 0.06, sized strictly at 0.25x Kelly (capped at 6%).
    """
    rng = random.Random(seed)
    equity = 100.0
    bars: list[OHLCVBar] = [
        OHLCVBar(idx=0, open=100.0, high=100.0, low=100.0, close=100.0, volume=1e6)
    ]

    for i in range(1, 401):
        true_p = rng.uniform(0.15, 0.85)
        mkt_p = min(0.95, max(0.05, true_p + rng.gauss(0.0, 0.065)))
        grok_p = min(0.95, max(0.05, true_p + rng.gauss(0.0, 0.035)))

        edge = grok_p - mkt_p
        prev = equity
        pnl_frac = 0.0

        if abs(edge) >= 0.06:
            bet_yes = edge > 0
            entry_price = mkt_p if bet_yes else (1.0 - mkt_p)
            est_prob = grok_p if bet_yes else (1.0 - grok_p)
            # 1% effective spread / slippage on prediction market CLOB
            fill_price = min(0.98, entry_price + 0.01)
            net_odds = (1.0 - fill_price) / fill_price
            full_kelly = (est_prob * net_odds - (1.0 - est_prob)) / max(net_odds, 1e-6)
            stake = max(0.0, min(0.06, full_kelly * 0.25))

            outcome_yes = rng.random() < true_p
            won = outcome_yes if bet_yes else (not outcome_yes)
            pnl_frac = (stake * net_odds) if won else (-stake)

        equity *= max(0.1, 1.0 + pnl_frac)
        bars.append(
            OHLCVBar(
                idx=i,
                open=round(prev, 4),
                high=round(max(prev, equity), 4),
                low=round(min(prev, equity), 4),
                close=round(equity, 4),
                volume=1e6,
            )
        )

    return run_backtest(
        "Polymarket Bayes 0.25x-Kelly EV",
        bars,
        lambda bs: [1.0 for _ in bs],
        fee_bps=0.0,  # spread already deducted in fill_price above
        slippage_bps=0.0,
        bars_per_year=200.0,
        include_funding=False,
    )


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--synthetic", action="store_true")
    p.parse_args()
    print(execute())


if __name__ == "__main__":
    main()
