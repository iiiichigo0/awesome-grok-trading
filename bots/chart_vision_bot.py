#!/usr/bin/env python3
"""Bot 6: Grok Vision + Liquidity Sweep Chart Scanner (`chart_vision_bot.py`).

Uses Grok's `x_search(enable_image_understanding=True)` to inspect chart screenshots
posted by top technical/orderflow traders on X alongside live market structure,
distinguishing clean liquidity sweeps / structural retests from crowded retail breakout traps.

Examples:
    python bots/chart_vision_bot.py --ticker BTC --demo --dry-run
    python bots/chart_vision_bot.py --ticker NVDA --demo --dry-run
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.display import print_banner, print_market_snapshot, print_verdict
from core.grok_client import GrokClient
from core.market_data import fetch_perp_snapshot
from core.models import CommitteeVerdict, Side, TradeSignal
from core.risk_engine import RiskConfig, RiskEngine

SYSTEM_PROMPT = """You are an institutional market-structure & chart-vision analyst using Grok's multimodal x_search.
When scanning charts shared on X for the given ticker:
1. Identify the dominant consensus chart level everyone is watching (equal highs/lows, obvious trendline, round number).
2. Classify whether current price action is a genuine HTF reclaim/retest or a crowded retail breakout trap.
3. Propose an exact entry, invalidation stop-loss (beyond liquidity sweep, not right on the obvious level), and take-profit.
Return STRICT JSON:
{
  "side": "LONG" | "SHORT" | "FLAT",
  "pattern": "string",
  "trap_risk": "LOW" | "MEDIUM" | "HIGH",
  "entry_price": number,
  "stop_loss": number,
  "take_profit": number,
  "confidence": 0.0-1.0,
  "estimated_win_prob": 0.0-1.0,
  "proposed_size_pct": 0.01-0.08,
  "leverage": 1.0-2.0,
  "rationale": "string"
}"""


def run_chart_vision(
    ticker: str,
    *,
    model: str = "grok-4.7",
    equity_usd: float = 10_000.0,
    demo: bool = False,
    as_json: bool = False,
) -> CommitteeVerdict:
    market = fetch_perp_snapshot(ticker, demo=demo)
    client = GrokClient(default_model=model, demo_mode=demo)
    p = market.price

    demo_payload = {
        "side": "LONG",
        "pattern": "4H Sweep of Prior Week Low + Reclaim of VWAP / Value Area Low",
        "trap_risk": "LOW",
        "entry_price": p,
        "stop_loss": round(p * 0.974, 4),
        "take_profit": round(p * 1.062, 4),
        "confidence": 0.73,
        "estimated_win_prob": 0.58,
        "proposed_size_pct": 0.06,
        "leverage": 1.5,
        "rationale": "Scanned 8 orderflow charts on X showing downside stops cleared below range low with spot delta absorption; stop placed below sweep wick.",
    }

    prompt = (
        f"Search X posts with charts (enable_image_understanding) for ${market.symbol} over the last 24h. "
        f"Current price is ${p:,.4f} (24h {market.change_24h_pct:+.2f}%, ATR14 {market.atr_14_pct:.2%}). "
        f"Evaluate key liquidity pools, consensus trap levels, and return STRICT JSON."
    )

    resp = client.respond(
        prompt,
        system=SYSTEM_PROMPT,
        model=model,
        tools=[
            GrokClient.build_x_search_tool(hours_back=24, enable_image_understanding=True),
        ],
        demo_payload=demo_payload,
        demo_citations=[f"https://x.com/search?q=%24{market.symbol}%20chart%20filter%3Aimages"],
    )
    parsed = resp.parse_json()

    side = Side(parsed.get("side", "FLAT").upper())
    if str(parsed.get("trap_risk", "LOW")).upper() == "HIGH":
        side = Side.FLAT

    signal = TradeSignal(
        bot_name="chart_vision_bot",
        symbol=market.symbol,
        side=side,
        entry_price=float(parsed.get("entry_price", p)),
        stop_loss=float(parsed.get("stop_loss", p * 0.975)),
        take_profit=float(parsed.get("take_profit", p * 1.06)),
        confidence=float(parsed.get("confidence", 0.55)),
        proposed_size_pct=float(parsed.get("proposed_size_pct", 0.05)),
        leverage=float(parsed.get("leverage", 1.5)),
        horizon_hours=24.0,
        catalyst=f"{parsed.get('pattern', 'Structure')} (Trap Risk: {parsed.get('trap_risk', 'UNKNOWN')})",
        rationale=str(parsed.get("rationale", "")),
        x_citations=resp.citations,
        model_used=resp.model,
        estimated_win_prob=float(parsed.get("estimated_win_prob", 0.56)),
    )

    decision, size_pct, notional, checks = RiskEngine(
        RiskConfig(
            equity_usd=equity_usd,
            peak_equity_usd=equity_usd,
            signal_sector="equities" if market.symbol in {"NVDA", "TSLA", "SPY", "QQQ"} else "crypto",
        )
    ).evaluate(signal, market)

    verdict = CommitteeVerdict(
        signal=signal,
        decision=decision,
        approved_size_pct=size_pct,
        approved_notional_usd=notional,
        checks=checks,
        citations=resp.citations,
        estimated_api_cost_usd=resp.estimated_cost_usd,
        summary=signal.catalyst,
    )

    if not as_json:
        print_banner(
            "GROK VISION & LIQUIDITY SWEEP SCANNER",
            f"Asset: {market.symbol} | Image Understanding: ENABLED | Model: {resp.model}",
        )
        print_market_snapshot(market)
    print_verdict(verdict, as_json=as_json)
    return verdict


def main() -> None:
    parser = argparse.ArgumentParser(description="Grok Multimodal Chart Vision Scanner")
    parser.add_argument("--ticker", default="BTC")
    parser.add_argument("--model", default="grok-4.7")
    parser.add_argument("--equity", type=float, default=10_000.0)
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    run_chart_vision(
        args.ticker,
        model=args.model,
        equity_usd=args.equity,
        demo=args.demo,
        as_json=args.json,
    )


if __name__ == "__main__":
    main()
