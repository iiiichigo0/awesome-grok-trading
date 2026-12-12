#!/usr/bin/env python3
"""Bot 2: Real-Time X Breaking News & Whale Flow Sniper (`x_breaking_news_bot.py`).

Uses Grok's native server-side `x_search(allowed_x_handles=...)` scoped to curated
high-signal X watchlists (macro news wires + on-chain whale trackers) to detect
market-moving catalysts, filter spoof/engagement-bait rumors, compute catalyst
half-life decay, and gate every trade through the 19-rule Python risk engine.

Examples:
    python bots/x_breaking_news_bot.py --watchlist onchain_whales --ticker ETH --demo --dry-run
    python bots/x_breaking_news_bot.py --watchlist macro_breaking --ticker BTC --hours 4
"""

from __future__ import annotations

import argparse
import json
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

WATCHLIST_FILE = ROOT / "prompts" / "watchlists.json"

SYSTEM_PROMPT = """You are a low-latency event-driven catalyst sniper powered by Grok x_search.
Your job:
1. Scan ONLY the allowed high-signal X handles within the requested lookback window.
2. Separate primary verified catalysts (ETF flows, exchange listings, protocol exploits, CPI/FOMC prints, large verified whale wallet inflows/outflows) from noise, satire, and unverified rumor engagement farming.
3. Score catalyst_authenticity (0-1), price_already_priced_in (0-1), and alpha_half_life_minutes.
4. If the catalyst is stale or already priced in (>0.70), return side="FLAT".
Return STRICT JSON:
{
  "side": "LONG" | "SHORT" | "FLAT",
  "catalyst_type": "macro|whale_flow|listing|exploit|regulatory|none",
  "catalyst_authenticity": 0.0-1.0,
  "priced_in_score": 0.0-1.0,
  "alpha_half_life_minutes": number,
  "headline": "string",
  "entry_price": number,
  "stop_loss": number,
  "take_profit": number,
  "confidence": 0.0-1.0,
  "estimated_win_prob": 0.0-1.0,
  "proposed_size_pct": 0.01-0.10,
  "leverage": 1.0-2.5,
  "rationale": "string"
}"""


def load_watchlist(name: str) -> list[str]:
    data = json.loads(WATCHLIST_FILE.read_text(encoding="utf-8"))
    if name not in data or not isinstance(data[name], list):
        valid = [k for k, v in data.items() if isinstance(v, list)]
        raise ValueError(f"Unknown watchlist '{name}'. Valid options: {', '.join(valid)}")
    return data[name]


def run_sniper(
    ticker: str,
    *,
    watchlist: str = "onchain_whales",
    hours: int = 6,
    model: str = "grok-4.3",
    equity_usd: float = 10_000.0,
    demo: bool = False,
    as_json: bool = False,
) -> CommitteeVerdict:
    handles = load_watchlist(watchlist)
    market = fetch_perp_snapshot(ticker, demo=demo)
    client = GrokClient(default_model=model, demo_mode=demo)

    prompt = (
        f"Scan the last {hours} hours of posts from {handles} about {market.symbol} "
        f"(current price ${market.price:,.4f}, 24h {market.change_24h_pct:+.2f}%). "
        f"Detect any fresh, high-authenticity market catalyst that is NOT yet fully priced in. "
        f"Return STRICT JSON."
    )

    tools = [
        GrokClient.build_x_search_tool(allowed_handles=handles, hours_back=max(24, hours)),
    ]

    p = market.price
    demo_payload = {
        "side": "LONG",
        "catalyst_type": "whale_flow" if watchlist == "onchain_whales" else "macro",
        "catalyst_authenticity": 0.86,
        "priced_in_score": 0.28,
        "alpha_half_life_minutes": 180,
        "headline": f"Verified smart-money wallets withdrew $48M {market.symbol} from CEX cold reserves in 45 min",
        "entry_price": p,
        "stop_loss": round(p * 0.978, 4),
        "take_profit": round(p * 1.046, 4),
        "confidence": 0.71,
        "estimated_win_prob": 0.58,
        "proposed_size_pct": 0.06,
        "leverage": 1.5,
        "rationale": "Multiple independent whale trackers confirmed exchange outflows while perp price lagged spot CVD.",
    }
    demo_citations = [f"https://x.com/{handles[0]}", f"https://x.com/{handles[1]}"]

    resp = client.respond(
        prompt,
        system=SYSTEM_PROMPT,
        model=model,
        tools=tools,
        demo_payload=demo_payload,
        demo_citations=demo_citations,
    )
    parsed = resp.parse_json()

    # Enforce hard priced-in & authenticity filter before even touching RiskEngine
    priced_in = float(parsed.get("priced_in_score", 0.5))
    auth = float(parsed.get("catalyst_authenticity", 0.5))
    raw_side = Side(parsed.get("side", "FLAT").upper())
    if priced_in > 0.70 or auth < 0.65:
        raw_side = Side.FLAT

    signal = TradeSignal(
        bot_name="x_breaking_news_bot",
        symbol=market.symbol,
        side=raw_side,
        entry_price=float(parsed.get("entry_price", p)),
        stop_loss=float(parsed.get("stop_loss", p * 0.98)),
        take_profit=float(parsed.get("take_profit", p * 1.045)),
        confidence=float(parsed.get("confidence", 0.5)),
        proposed_size_pct=float(parsed.get("proposed_size_pct", 0.05)),
        leverage=float(parsed.get("leverage", 1.5)),
        horizon_hours=round(float(parsed.get("alpha_half_life_minutes", 120)) / 60.0, 2),
        catalyst=f"[{parsed.get('catalyst_type', 'event')}] {parsed.get('headline', '')} (auth={auth:.0%}, priced_in={priced_in:.0%})",
        rationale=str(parsed.get("rationale", "")),
        x_citations=resp.citations,
        model_used=resp.model,
        estimated_win_prob=float(parsed.get("estimated_win_prob", 0.55)),
        metadata={"watchlist": watchlist, "handles": handles},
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
        summary=f"{decision.value}: {signal.catalyst}",
    )

    if not as_json:
        print_banner(
            "GROK X BREAKING NEWS & WHALE SNIPER",
            f"Watchlist: {watchlist} ({len(handles)} handles) | Model: {resp.model}",
        )
        print_market_snapshot(market)
    print_verdict(verdict, as_json=as_json)
    return verdict


def main() -> None:
    parser = argparse.ArgumentParser(description="Grok Real-Time X Breaking News & Whale Sniper")
    parser.add_argument("--ticker", default="ETH")
    parser.add_argument("--watchlist", default="onchain_whales", help="Key from prompts/watchlists.json")
    parser.add_argument("--hours", type=int, default=6, help="Lookback window in hours")
    parser.add_argument("--model", default="grok-4.3", help="Fast low-cost scanner model (grok-4.3 recommended)")
    parser.add_argument("--equity", type=float, default=10_000.0)
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    run_sniper(
        args.ticker,
        watchlist=args.watchlist,
        hours=args.hours,
        model=args.model,
        equity_usd=args.equity,
        demo=args.demo,
        as_json=args.json,
    )


if __name__ == "__main__":
    main()
