"""End-to-end smoke tests for all 6 Grok trading bots in offline --demo --dry-run mode."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from bots.chart_vision_bot import run_chart_vision
from bots.funding_sentiment_bot import run_funding_squeeze
from bots.narrative_rotation_bot import run_rotation_scan
from bots.polymarket_edge_bot import scan_polymarket
from bots.x_alpha_desk import run_desk
from bots.x_breaking_news_bot import run_sniper
from core.models import RiskDecision
from core.portfolio import PaperPortfolio


class TestBotsDemoEndToEnd(unittest.TestCase):
    def test_bot_1_x_alpha_desk_demo(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Path(tmp) / "ledger.json"
            verdict = run_desk("BTC", demo=True, paper=True, as_json=True, ledger_path=str(ledger))
            self.assertIn(verdict.decision, (RiskDecision.GO, RiskDecision.GO_SMALLER))
            self.assertEqual(len(verdict.opinions), 4)
            self.assertTrue(ledger.exists())
            pf = PaperPortfolio(state_path=ledger)
            self.assertEqual(len(pf.positions), 1)

    def test_bot_2_x_breaking_news_demo(self) -> None:
        verdict = run_sniper("ETH", watchlist="onchain_whales", demo=True, as_json=True)
        self.assertEqual(len(verdict.checks), 19)
        self.assertIn(verdict.decision, (RiskDecision.GO, RiskDecision.GO_SMALLER))

    def test_bot_3_funding_sentiment_demo(self) -> None:
        v_btc = run_funding_squeeze("BTC", demo=True, as_json=True)
        v_sol = run_funding_squeeze("SOL", demo=True, as_json=True)
        self.assertEqual(v_btc.signal.side.value, "LONG")
        self.assertEqual(v_sol.signal.side.value, "SHORT")

    def test_bot_4_polymarket_edge_demo(self) -> None:
        res = scan_polymarket(limit=3, demo=True, as_json=True)
        self.assertEqual(len(res), 3)
        self.assertTrue(any(r["action"] in ("BUY YES", "BUY NO") for r in res))

    def test_bot_5_narrative_rotation_demo(self) -> None:
        out = run_rotation_scan(demo=True, as_json=True)
        self.assertEqual(len(out["rankings"]), 6)
        self.assertEqual(out["rankings"][0]["allocation"], "OVERWEIGHT (LONG)")

    def test_bot_6_chart_vision_demo(self) -> None:
        verdict = run_chart_vision("BTC", demo=True, as_json=True)
        self.assertIn(verdict.decision, (RiskDecision.GO, RiskDecision.GO_SMALLER))


if __name__ == "__main__":
    unittest.main()
