#!/usr/bin/env python3
"""Bot 3: Perp Funding Rate x X Sentiment Squeeze Bot (`funding_sentiment_bot.py`).

Combines hard derivatives positioning (Binance/Hyperliquid 8h funding rate + Open Interest)
with Grok's native `x_search` Crypto-Twitter crowding & euphoria score to catch
contrarian short-squeeze and long-flush setups.

Core Edge:
- Negative funding + bearish/skeptical CT sentiment + rising price -> SHORT SQUEEZE (LONG)
- Extreme positive funding (>+0.04%/8h) + euphoric CT laser-eyes -> LONG FLUSH (SHORT)

Examples:
    python bots/funding_sentiment_bot.py --ticker SOL --demo --dry-run
    python bots/funding_sentiment_bot.py --ticker BTC --demo --dry-run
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

SYSTEM_PROMPT = """You are a crypto derivatives positioning & CT sentiment analyst using x_search.
Evaluate the last 24h of X posts for the given ticker and measure:
- ct_sentiment_score: float in [-1.0, +1.0] (-1.0 = max capitulation/fear, +1.0 = max euphoria/leverage greed)
- crowding_label: "CROWDED_SHORTS" | "CROWDED_LONGS" | "BALANCED"
- top_narratives: list of 3 concise bullets observed on X
- contrarian_warning: why fading the crowd could fail right now

Return STRICT JSON:
{
  "ct_sentiment_score": number,
  "crowding_label": "CROWDED_SHORTS" | "CROWDED_LONGS" | "BALANCED",
  "top_narratives": ["...", "...", "..."],
  "contrarian_warning": "string"
}"""


def run_funding_squeeze(
    ticker: str,
    *,
    model: str = "grok-4.3",
    equity_usd: float = 10_000.0,
    demo: bool = False,
    as_json: bool = False,
) -> CommitteeVerdict:
    market = fetch_perp_snapshot(ticker, demo=demo)
    client = GrokClient(default_model=model, demo_mode=demo)

    # Deterministic demo CT sentiment aligned with demo market funding
    demo_sent = -0.52 if market.funding_rate_8h < 0 else (0.74 if market.funding_rate_8h > 0.0003 else 0.12)
    demo_crowd = (
        "CROWDED_SHORTS"
        if demo_sent < -0.35
        else ("CROWDED_LONGS" if demo_sent > 0.55 else "BALANCED")
    )
    demo_payload = {
        "ct_sentiment_score": demo_sent,
        "crowding_label": demo_crowd,
        "top_narratives": [
            f"Traders calling local {'top and shorting' if demo_sent < 0 else 'supercycle breakout'} on ${market.symbol}",
            f"Funding rate ({market.funding_rate_8h:+.4%}/8h) confirms one-sided perp skew",
            "High engagement on leveraged liquidation heatmaps",
        ],
        "contrarian_warning": "Strong spot trend can sustain extreme funding longer than expected — require hard stop.",
    }

    resp = client.respond(
        f"Measure live X / Crypto Twitter sentiment and leverage crowding for ${market.symbol} over the last 24h.",
        system=SYSTEM_PROMPT,
        model=model,
        tools=[GrokClient.build_x_search_tool(hours_back=24)],
        demo_payload=demo_payload,
        demo_citations=[f"https://x.com/search?q=%24{market.symbol}%20funding"],
    )
    parsed = resp.parse_json()

    ct_score = float(parsed.get("ct_sentiment_score", 0.0))
    funding_apr = market.funding_rate_8h * 3 * 365 * 100  # % annualized
    p = market.price

    # Quantitative squeeze scoring: combine hard funding + Grok CT crowding
    if market.funding_rate_8h <= -0.0001 and ct_score <= -0.25:
        side = Side.LONG
        sl = round(p * (1.0 - max(0.022, market.atr_14_pct * 0.9)), 4)
        tp = round(p * (1.0 + max(0.055, market.atr_14_pct * 2.2)), 4)
        conf = min(0.84, 0.62 + abs(ct_score) * 0.25)
        catalyst = f"SHORT SQUEEZE SETUP: 8h funding {market.funding_rate_8h:+.4%} ({funding_apr:+.1f}% APR) + bearish CT score {ct_score:+.2f}"
    elif market.funding_rate_8h >= 0.00035 and ct_score >= 0.50:
        side = Side.SHORT
        sl = round(p * (1.0 + max(0.025, market.atr_14_pct * 0.85)), 4)
        tp = round(p * (1.0 - max(0.060, market.atr_14_pct * 2.1)), 4)
        conf = min(0.82, 0.60 + ct_score * 0.22)
        catalyst = f"LONG FLUSH SETUP: 8h funding {market.funding_rate_8h:+.4%} ({funding_apr:+.1f}% APR) + euphoric CT score {ct_score:+.2f}"
    else:
        side = Side.FLAT
        sl = round(p * 0.97, 4)
        tp = round(p * 1.06, 4)
        conf = 0.45
        catalyst = f"NO EXTREMES: Funding {market.funding_rate_8h:+.4%} and CT score {ct_score:+.2f} are balanced."

    signal = TradeSignal(
        bot_name="funding_sentiment_bot",
        symbol=market.symbol,
        side=side,
        entry_price=p,
        stop_loss=sl,
        take_profit=tp,
        confidence=round(conf, 3),
        proposed_size_pct=0.07,
        leverage=2.0,
        horizon_hours=48.0,
        catalyst=catalyst,
        rationale="; ".join(parsed.get("top_narratives", [])[:2]),
        x_citations=resp.citations,
        model_used=resp.model,
        estimated_win_prob=0.58 if side != Side.FLAT else 0.50,
        metadata={"ct_sentiment_score": ct_score, "funding_apr_pct": round(funding_apr, 2)},
    )

    decision, size_pct, notional, checks = RiskEngine(
        RiskConfig(equity_usd=equity_usd, peak_equity_usd=equity_usd)
    ).evaluate(signal, market)

    verdict = CommitteeVerdict(
        signal=signal,
        decision=decision,
        approved_size_pct=size_pct,
        approved_notional_usd=notional,
        checks=checks,
        citations=resp.citations,
        estimated_api_cost_usd=resp.estimated_cost_usd,
        summary=catalyst,
    )

    if not as_json:
        print_banner(
            "GROK PERP FUNDING x X SENTIMENT SQUEEZE BOT",
            f"Asset: {market.symbol} | CT Score: {ct_score:+.2f} | Crowding: {parsed.get('crowding_label')}",
        )
        print_market_snapshot(market)
    print_verdict(verdict, as_json=as_json)
    return verdict


def main() -> None:
    parser = argparse.ArgumentParser(description="Perp Funding x X Sentiment Squeeze Bot")
    parser.add_argument("--ticker", default="SOL", help="Perp symbol (BTC, ETH, SOL, HYPE)")
    parser.add_argument("--model", default="grok-4.3")
    parser.add_argument("--equity", type=float, default=10_000.0)
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    run_funding_squeeze(
        args.ticker,
        model=args.model,
        equity_usd=args.equity,
        demo=args.demo,
        as_json=args.json,
    )


if __name__ == "__main__":
    main()
