#!/usr/bin/env python3
"""Master Backtest Leaderboard Runner (`backtests/run_all.py`).

Executes all 8 strict lag=1 strategies with fees, slippage, funding, and In-Sample /
Out-of-Sample splits, printing a side-by-side performance leaderboard.

Usage:
    python backtests/run_all.py --synthetic
    python backtests/run_all.py --synthetic --json
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backtests import (
    bt_crypto_trend_vol_target,
    bt_funding_squeeze,
    bt_liquidation_cascade_reversion,
    bt_narrative_rotation,
    bt_overnight_regime_filter,
    bt_pairs_stat_arb,
    bt_polymarket_bayes_ev,
    bt_x_catalyst_momentum,
)
from backtests.engine import BacktestMetrics
from core.display import print_banner, print_table


def run_all_backtests() -> list[BacktestMetrics]:
    results = [
        bt_funding_squeeze.execute(),
        bt_x_catalyst_momentum.execute(),
        bt_crypto_trend_vol_target.execute(),
        bt_liquidation_cascade_reversion.execute(),
        bt_narrative_rotation.execute(),
        bt_pairs_stat_arb.execute(),
        bt_polymarket_bayes_ev.execute(),
        bt_overnight_regime_filter.execute(),
    ]
    results.sort(key=lambda m: m.sharpe_net, reverse=True)
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="Run all 8 grok-trading backtests")
    parser.add_argument("--synthetic", action="store_true", help="Run on deterministic synthetic data")
    parser.add_argument("--json", action="store_true", help="Emit JSON output")
    args = parser.parse_args()

    results = run_all_backtests()
    if args.json:
        print(json.dumps([asdict(r) for r in results], indent=2))
        return

    print_banner(
        "GROK-TRADING BACKTEST LEADERBOARD (STRICT LAG=1 · NET OF FEES/SLIPPAGE/FUNDING)",
        "Mode: Deterministic Synthetic Stress Suite | In-Sample 65% / Out-of-Sample 35%",
    )
    rows = [
        [
            r.strategy_name,
            f"{r.total_return_gross:+.1f}%",
            f"{r.total_return_net:+.1f}%",
            f"{r.sharpe_net:+.2f}",
            f"{r.is_sharpe_net:+.2f}/{r.oos_sharpe_net:+.2f}",
            f"-{r.max_drawdown_net:.1f}%",
            f"{r.win_rate:.0f}%",
            f"{r.profit_factor:.2f}",
        ]
        for r in results
    ]
    print_table(
        ["Strategy", "Gross%", "Net%", "Sharpe", "IS/OOS", "MaxDD", "Win%", "PF"],
        rows,
    )
    print(
        "\nNote: Synthetic runs verify engine math, cost drag, and lag=1 integrity — NOT future live returns.\n"
        "Pass `--csv your_data.csv` to any single-asset backtest to test real historical exchange bars."
    )


if __name__ == "__main__":
    main()
