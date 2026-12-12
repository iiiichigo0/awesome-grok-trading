#!/usr/bin/env python3
"""Bot 1: Grok 4.20 4-Agent Committee Trading Desk (`x_alpha_desk.py`).

Uses Grok's native multi-agent reasoning (Captain / Harper / Benjamin / Lucas)
plus server-side `x_search`, `web_search`, and `code_execution` to debate a trade
from both sides, then passes the proposal through the 19-rule deterministic Python
risk engine to emit GO / GO_SMALLER / NO_GO.

Examples:
    python bots/x_alpha_desk.py --ticker BTC --dry-run --demo
    python bots/x_alpha_desk.py --ticker SOL --equity 25000 --dry-run
    python bots/x_alpha_desk.py --ticker HYPE --paper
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
from core.models import AgentOpinion, CommitteeVerdict, MarketSnapshot, Side, TradeSignal
from core.portfolio import PaperPortfolio
from core.risk_engine import RiskConfig, RiskEngine

SYSTEM_PROMPT = """You are the Grok Multi-Agent Quantitative Trading Desk running four internal roles:
1. Harper (Live X & Web Researcher): scans real-time X posts, whale flows, and breaking catalysts via x_search/web_search. Filters spam, engagement bait, and stale rumors.
2. Benjamin (Quant & Risk Analyst): checks volatility (ATR), funding rate, open interest, reward-to-risk geometry, and realistic win probability.
3. Lucas (Contrarian Bear / Devil's Advocate): actively attacks the bull/bear thesis, identifies liquidity traps, crowded positioning, and invalidation levels.
4. Captain (Portfolio Manager): synthesizes the debate and outputs ONE structured JSON proposal.

Rules:
- If edge is unclear or positioning is too crowded, output side="FLAT".
- Never fabricate citations. Only cite real posts/URLs found by tools.
- Return STRICT JSON matching this exact schema:
{
  "side": "LONG" | "SHORT" | "FLAT",
  "entry_price": number,
  "stop_loss": number,
  "take_profit": number,
  "confidence": number (0.0-1.0),
  "estimated_win_prob": number (0.0-1.0),
  "proposed_size_pct": number (0.01-0.15),
  "leverage": number (1.0-3.0),
  "horizon_hours": number,
  "catalyst": "string",
  "rationale": "string",
  "opinions": [
    {"agent_name": "Harper", "role": "X/Web Researcher", "stance": "LONG|SHORT|FLAT", "confidence": 0.72, "thesis": "...", "key_evidence": ["..."], "risks": ["..."]},
    {"agent_name": "Benjamin", "role": "Quant Analyst", "stance": "LONG|SHORT|FLAT", "confidence": 0.68, "thesis": "...", "key_evidence": ["..."], "risks": ["..."]},
    {"agent_name": "Lucas", "role": "Contrarian Critic", "stance": "LONG|SHORT|FLAT", "confidence": 0.60, "thesis": "...", "key_evidence": ["..."], "risks": ["..."]},
    {"agent_name": "Captain", "role": "Portfolio Manager", "stance": "LONG|SHORT|FLAT", "confidence": 0.70, "thesis": "...", "key_evidence": ["..."], "risks": ["..."]}
  ]
}"""


def _demo_fixture(market: MarketSnapshot) -> tuple[dict, list[str]]:
    p = market.price
    is_short_squeeze = market.funding_rate_8h < 0
    if is_short_squeeze:
        side = "LONG"
        sl = round(p * (1.0 - max(0.018, market.atr_14_pct * 0.85)), 4)
        tp = round(p * (1.0 + max(0.048, market.atr_14_pct * 2.1)), 4)
        catalyst = "Negative perp funding (-19.7% APR) diverging from spot ETF inflows & whale accumulation on X"
        rationale = "Shorts are paying to stay crowded below resistance while spot demand absorbs dips; asymmetric squeeze setup."
    else:
        side = "SHORT" if market.funding_rate_8h > 0.00035 else "LONG"
        if side == "SHORT":
            sl = round(p * 1.032, 4)
            tp = round(p * 0.925, 4)
            catalyst = "Elevated retail euphoria on CT + crowded positive funding (+52% APR) after parabolic 24h move"
            rationale = "Late leverage longs vulnerable to flush back into high-volume node; strong 2.3R fade."
        else:
            sl = round(p * 0.972, 4)
            tp = round(p * 1.068, 4)
            catalyst = "Steady institutional spot bid + constructive X developer & ecosystem momentum"
            rationale = "Clean trend continuation with healthy neutral funding and controlled volatility."

    payload = {
        "side": side,
        "entry_price": p,
        "stop_loss": sl,
        "take_profit": tp,
        "confidence": 0.74,
        "estimated_win_prob": 0.59,
        "proposed_size_pct": 0.08,
        "leverage": 2.0,
        "horizon_hours": 36,
        "catalyst": catalyst,
        "rationale": rationale,
        "opinions": [
            {
                "agent_name": "Harper",
                "role": "Live X & Web Researcher",
                "stance": side,
                "confidence": 0.77,
                "thesis": catalyst,
                "key_evidence": [
                    f"x_search detected 3.2x surge in verified on-chain accumulation threads for {market.symbol}",
                    "No adverse protocol exploit, unlock cliff, or regulatory shock in last 24h",
                ],
                "risks": ["Headline risk around upcoming US macro calendar"],
            },
            {
                "agent_name": "Benjamin",
                "role": "Quant & Code Execution",
                "stance": side,
                "confidence": 0.72,
                "thesis": f"ATR14={market.atr_14_pct:.2%}, 8h funding={market.funding_rate_8h:+.4%}, R:R>{2.1:.1f}x with positive quarter-Kelly edge.",
                "key_evidence": [
                    f"Liquidity deep (${market.volume_24h_usd/1e9:.2f}B 24h vol, {market.spread_bps:.1f} bps spread)",
                    "Historical funding-divergence setups show 57-61% hit rate over 24-48h windows",
                ],
                "risks": ["Stop distance must stay wide enough to survive 1h wick noise"],
            },
            {
                "agent_name": "Lucas",
                "role": "Contrarian Critic",
                "stance": "FLAT",
                "confidence": 0.61,
                "thesis": "Crowd consensus on X can reverse abruptly on thin Asian session liquidity.",
                "key_evidence": [
                    "If spot bid stalls above key resistance, breakout turns into bull/bear trap",
                ],
                "risks": ["Keep position strictly <= quarter-Kelly and enforce hard stop"],
            },
            {
                "agent_name": "Captain",
                "role": "Portfolio Manager",
                "stance": side,
                "confidence": 0.74,
                "thesis": f"Approve {side} {market.symbol} with defined stop at ${sl:,.2f} and target ${tp:,.2f}, subject to 19-rule Python risk gate.",
                "key_evidence": ["Asymmetric payoff justifies taking risk with Lucas's size discipline"],
                "risks": ["Auto-invalidate if catalyst reverses on breaking X news"],
            },
        ],
    }
    citations = [
        f"https://x.com/search?q=%24{market.symbol}%20whale%20OR%20funding",
        "https://docs.x.ai/docs/guides/tools/search-tools",
    ]
    return payload, citations


def run_desk(
    ticker: str,
    *,
    model: str = "grok-4.20-multi-agent",
    equity_usd: float = 10_000.0,
    demo: bool = False,
    paper: bool = False,
    as_json: bool = False,
    ledger_path: str = ".grok_paper_ledger.json",
) -> CommitteeVerdict:
    market = fetch_perp_snapshot(ticker, demo=demo)
    client = GrokClient(default_model=model, demo_mode=demo)

    prompt = (
        f"Analyze {market.symbol} for a 12-48 hour systematic trade.\n"
        f"Live market snapshot:\n"
        f"- Price: ${market.price:,.4f} (24h: {market.change_24h_pct:+.2f}%)\n"
        f"- 24h Volume: ${market.volume_24h_usd:,.0f} | Spread: {market.spread_bps:.2f} bps\n"
        f"- 8h Funding Rate: {market.funding_rate_8h:+.5%} | Open Interest: ${market.open_interest_usd:,.0f}\n"
        f"- ATR(14): {market.atr_14_pct:.2%}\n\n"
        f"Use x_search to inspect the last 24h of high-signal X posts on ${market.symbol} "
        f"(whale flows, breaking catalysts, CT positioning) and web_search for macro/news context. "
        f"Run the 4-agent debate (Harper, Benjamin, Lucas, Captain) and output STRICT JSON."
    )

    tools = [
        GrokClient.build_x_search_tool(hours_back=24),
        GrokClient.build_web_search_tool(),
        {"type": "code_execution"},
    ]

    demo_payload, demo_citations = _demo_fixture(market)
    resp = client.respond(
        prompt,
        system=SYSTEM_PROMPT,
        model=model,
        tools=tools,
        reasoning_effort="high",
        demo_payload=demo_payload,
        demo_citations=demo_citations,
    )
    parsed = resp.parse_json()

    opinions = [
        AgentOpinion(
            agent_name=o.get("agent_name", "Agent"),
            role=o.get("role", "Analyst"),
            stance=Side(o.get("stance", "FLAT").upper()),
            confidence=float(o.get("confidence", 0.5)),
            thesis=str(o.get("thesis", "")),
            key_evidence=list(o.get("key_evidence", [])),
            risks=list(o.get("risks", [])),
        )
        for o in parsed.get("opinions", [])
    ]

    signal = TradeSignal(
        bot_name="x_alpha_desk",
        symbol=market.symbol,
        side=Side(parsed.get("side", "FLAT").upper()),
        entry_price=float(parsed.get("entry_price", market.price)),
        stop_loss=float(parsed.get("stop_loss", market.price * 0.97)),
        take_profit=float(parsed.get("take_profit", market.price * 1.06)),
        confidence=float(parsed.get("confidence", 0.5)),
        proposed_size_pct=float(parsed.get("proposed_size_pct", 0.05)),
        leverage=float(parsed.get("leverage", 1.5)),
        horizon_hours=float(parsed.get("horizon_hours", 24.0)),
        catalyst=str(parsed.get("catalyst", "")),
        rationale=str(parsed.get("rationale", "")),
        x_citations=resp.citations,
        model_used=resp.model,
        estimated_win_prob=float(parsed.get("estimated_win_prob", 0.55)),
    )

    portfolio = PaperPortfolio(state_path=ledger_path, initial_equity_usd=equity_usd)
    risk_cfg = RiskConfig(
        equity_usd=portfolio.equity_usd,
        peak_equity_usd=portfolio.peak_equity_usd,
        daily_pnl_usd=portfolio.daily_pnl_usd,
        open_positions=portfolio.positions,
        signal_sector="crypto" if market.symbol not in {"NVDA", "TSLA", "SPY", "QQQ"} else "equities",
        live_mode=False,
    )
    decision, approved_size, approved_notional, checks = RiskEngine(risk_cfg).evaluate(
        signal, market
    )

    verdict = CommitteeVerdict(
        signal=signal,
        decision=decision,
        approved_size_pct=approved_size,
        approved_notional_usd=approved_notional,
        checks=checks,
        opinions=opinions,
        citations=resp.citations,
        estimated_api_cost_usd=resp.estimated_cost_usd,
        summary=f"{decision.value}: {signal.side.value} {signal.symbol} @ ${signal.entry_price:,.2f}",
    )

    if not as_json:
        print_banner(
            "GROK 4.20 MULTI-AGENT TRADING DESK",
            f"Ticker: {market.symbol} | Mode: {'DEMO' if client.demo_mode else 'LIVE XAI API'} | Execution: {'PAPER' if paper else 'DRY-RUN'}",
        )
        print_market_snapshot(market)
    print_verdict(verdict, as_json=as_json)

    if paper and verdict.approved_notional_usd > 0:
        pos = portfolio.execute_paper(verdict, sector=risk_cfg.signal_sector)
        if pos and not as_json:
            print(f"[PAPER LEDGER] Opened {pos.position_id}: {pos.side.value} {pos.symbol} ${pos.notional_usd:,.2f} (fee ${pos.fees_usd:.2f})")

    return verdict


def main() -> None:
    parser = argparse.ArgumentParser(description="Grok 4.20 4-Agent Committee Trading Desk")
    parser.add_argument("--ticker", default="BTC", help="Asset ticker (BTC, ETH, SOL, HYPE, NVDA, TSLA)")
    parser.add_argument("--model", default="grok-4.20-multi-agent", help="xAI model ID")
    parser.add_argument("--equity", type=float, default=10_000.0, help="Account equity in USD")
    parser.add_argument("--demo", action="store_true", help="Force offline deterministic demo mode")
    parser.add_argument("--dry-run", action="store_true", help="Evaluate only; do not write paper ledger")
    parser.add_argument("--paper", action="store_true", help="Record approved trades in local paper ledger")
    parser.add_argument("--json", action="store_true", help="Emit structured JSON output")
    args = parser.parse_args()

    run_desk(
        args.ticker,
        model=args.model,
        equity_usd=args.equity,
        demo=args.demo,
        paper=args.paper and not args.dry_run,
        as_json=args.json,
    )


if __name__ == "__main__":
    main()
