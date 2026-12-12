"""Unit tests proving strict lag=1 no-lookahead integrity and cost deduction."""

from __future__ import annotations

import unittest

from backtests.engine import run_backtest
from backtests.run_all import run_all_backtests
from core.market_data import OHLCVBar


class TestBacktestEngine(unittest.TestCase):
    def test_strict_lag_1_prevents_same_bar_lookahead(self) -> None:
        """A weight activated ON bar 10 must NOT capture bar 10's jump — only bar 11+."""
        bars = []
        price = 100.0
        for i in range(30):
            if i == 10:
                price = 150.0  # +50% jump on bar 10
            bars.append(
                OHLCVBar(idx=i, open=price, high=price, low=price, close=price, volume=1e6)
            )

        # Signal turns ON at bar 10 (after seeing the jump) and turns OFF at bar 11
        def reactive_weights(bs: list[OHLCVBar]) -> list[float]:
            return [1.0 if i == 10 else 0.0 for i in range(len(bs))]

        res = run_backtest(
            "Lag Check",
            bars,
            reactive_weights,
            fee_bps=0.0,
            slippage_bps=0.0,
            include_funding=False,
        )
        # Because price was flat from bar 10 -> 11, gross return MUST be 0.0% (not +50%!)
        self.assertAlmostEqual(res.total_return_gross, 0.0, places=4)

    def test_fees_reduce_net_below_gross(self) -> None:
        bars = [
            OHLCVBar(
                idx=i,
                open=100.0 + i,
                high=101.0 + i,
                low=99.0 + i,
                close=100.0 + i,
                volume=1e6,
            )
            for i in range(40)
        ]
        # Frequent switching generates turnover and fees
        res = run_backtest(
            "Fee Check",
            bars,
            lambda bs: [1.0 if i % 2 == 0 else 0.0 for i in range(len(bs))],
            fee_bps=10.0,
            slippage_bps=5.0,
            include_funding=False,
        )
        self.assertLess(res.total_return_net, res.total_return_gross)

    def test_all_eight_synthetic_backtests_execute(self) -> None:
        results = run_all_backtests()
        self.assertEqual(len(results), 8)
        for m in results:
            self.assertGreater(m.n_bars, 100)
            self.assertGreaterEqual(m.max_drawdown_net, 0.0)


if __name__ == "__main__":
    unittest.main()
