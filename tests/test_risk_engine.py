"""Unit tests proving all 19 deterministic risk rules work as designed."""

from __future__ import annotations

import os
import unittest
from datetime import datetime, timedelta, timezone

from core.models import MarketSnapshot, Position, RiskDecision, Side, TradeSignal
from core.risk_engine import RiskConfig, RiskEngine


def _good_market() -> MarketSnapshot:
    return MarketSnapshot(
        symbol="BTC",
        venue="test",
        price=100_000.0,
        volume_24h_usd=5_000_000_000.0,
        spread_bps=1.0,
        funding_rate_8h=0.0001,
        atr_14_pct=0.03,
    )


def _good_signal(**overrides) -> TradeSignal:
    defaults = dict(
        bot_name="test_bot",
        symbol="BTC",
        side=Side.LONG,
        entry_price=100_000.0,
        stop_loss=97_500.0,   # 2.5% stop
        take_profit=106_500.0,  # 6.5% TP -> 2.6R
        confidence=0.75,
        proposed_size_pct=0.06,
        leverage=2.0,
        estimated_win_prob=0.60,
    )
    defaults.update(overrides)
    return TradeSignal(**defaults)


class TestRiskEngine(unittest.TestCase):
    def test_clean_signal_passes_all_19_rules(self) -> None:
        engine = RiskEngine(RiskConfig(equity_usd=10_000.0, peak_equity_usd=10_000.0))
        decision, size_pct, notional, checks = engine.evaluate(_good_signal(), _good_market())
        self.assertEqual(len(checks), 19)
        self.assertEqual(decision, RiskDecision.GO)
        self.assertAlmostEqual(size_pct, 0.06)
        self.assertAlmostEqual(notional, 600.0)

    def test_daily_loss_kill_switch_blocks(self) -> None:
        cfg = RiskConfig(equity_usd=10_000.0, daily_pnl_usd=-350.0, max_daily_loss_pct=0.03)
        decision, _, _, checks = RiskEngine(cfg).evaluate(_good_signal(), _good_market())
        self.assertEqual(decision, RiskDecision.NO_GO)
        r01 = next(c for c in checks if c.rule_id == "R01")
        self.assertFalse(r01.passed)

    def test_drawdown_kill_switch_blocks(self) -> None:
        cfg = RiskConfig(equity_usd=8_500.0, peak_equity_usd=10_000.0, max_drawdown_pct=0.12)
        decision, _, _, checks = RiskEngine(cfg).evaluate(_good_signal(), _good_market())
        self.assertEqual(decision, RiskDecision.NO_GO)
        self.assertFalse(next(c for c in checks if c.rule_id == "R02").passed)

    def test_oversized_position_triggers_go_smaller(self) -> None:
        sig = _good_signal(proposed_size_pct=0.25)  # exceeds 10% cap & 1.5% risk-at-stop
        decision, size_pct, _, _ = RiskEngine().evaluate(sig, _good_market())
        self.assertEqual(decision, RiskDecision.GO_SMALLER)
        self.assertLessEqual(size_pct, 0.10)

    def test_excessive_leverage_blocked(self) -> None:
        sig = _good_signal(leverage=10.0)
        decision, _, _, checks = RiskEngine().evaluate(sig, _good_market())
        self.assertEqual(decision, RiskDecision.NO_GO)
        self.assertFalse(next(c for c in checks if c.rule_id == "R06").passed)

    def test_invalid_stop_geometry_blocked(self) -> None:
        # LONG with stop above entry must fail R10
        sig = _good_signal(stop_loss=102_000.0)
        decision, _, _, checks = RiskEngine().evaluate(sig, _good_market())
        self.assertEqual(decision, RiskDecision.NO_GO)
        self.assertFalse(next(c for c in checks if c.rule_id == "R10").passed)

    def test_illiquid_spread_and_volume_blocked(self) -> None:
        bad_mkt = _good_market()
        bad_mkt.volume_24h_usd = 50_000.0
        bad_mkt.spread_bps = 80.0
        decision, _, _, checks = RiskEngine().evaluate(_good_signal(), bad_mkt)
        self.assertEqual(decision, RiskDecision.NO_GO)
        self.assertFalse(next(c for c in checks if c.rule_id == "R13").passed)
        self.assertFalse(next(c for c in checks if c.rule_id == "R14").passed)

    def test_adverse_funding_blocked(self) -> None:
        bad_mkt = _good_market()
        bad_mkt.funding_rate_8h = 0.0025  # +0.25% / 8h paying to stay long
        decision, _, _, checks = RiskEngine().evaluate(_good_signal(side=Side.LONG), bad_mkt)
        self.assertEqual(decision, RiskDecision.NO_GO)
        self.assertFalse(next(c for c in checks if c.rule_id == "R15").passed)

    def test_stale_signal_blocked(self) -> None:
        stale_ts = (datetime.now(timezone.utc) - timedelta(minutes=20)).isoformat()
        sig = _good_signal(created_at_utc=stale_ts)
        decision, _, _, checks = RiskEngine().evaluate(sig, _good_market())
        self.assertEqual(decision, RiskDecision.NO_GO)
        self.assertFalse(next(c for c in checks if c.rule_id == "R17").passed)

    def test_duplicate_open_symbol_blocked(self) -> None:
        existing = Position(
            position_id="p1",
            symbol="BTC",
            side=Side.LONG,
            entry_price=99_000.0,
            notional_usd=500.0,
            leverage=1.0,
            stop_loss=95_000.0,
            take_profit=105_000.0,
            opened_at_utc=datetime.now(timezone.utc).isoformat(),
            bot_name="test",
        )
        cfg = RiskConfig(open_positions=[existing])
        decision, _, _, checks = RiskEngine(cfg).evaluate(_good_signal(), _good_market())
        self.assertEqual(decision, RiskDecision.NO_GO)
        self.assertFalse(next(c for c in checks if c.rule_id == "R18").passed)

    def test_live_mode_blocked_without_arm_env(self) -> None:
        prev = os.environ.pop("LIVE_TRADING_ARMED", None)
        try:
            cfg = RiskConfig(live_mode=True)
            decision, _, _, checks = RiskEngine(cfg).evaluate(_good_signal(), _good_market())
            self.assertEqual(decision, RiskDecision.NO_GO)
            self.assertFalse(next(c for c in checks if c.rule_id == "R19").passed)
        finally:
            if prev is not None:
                os.environ["LIVE_TRADING_ARMED"] = prev


if __name__ == "__main__":
    unittest.main()
