#!/usr/bin/env python3
"""Bot 4: Polymarket Real-Time News & Bayesian EV Bot (`polymarket_edge_bot.py`).

Pulls active high-liquidity Polymarket contracts from the public Gamma API, uses Grok 4.7
with native `x_search` + `web_search` + `code_execution` to estimate an independent
Bayesian posterior probability, and flags contracts where |p_grok - p_market| > min_edge
using strict quarter-Kelly sizing.

Examples:
    python bots/polymarket_edge_bot.py --limit 3 --demo --dry-run
    python bots/polymarket_edge_bot.py --limit 5 --min-edge 0.06
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.display import print_banner, print_table
from core.grok_client import GrokClient
from core.market_data import PolymarketContract, fetch_polymarkets

SYSTEM_PROMPT = """You are a superforecasting & prediction-market Bayesian analyst powered by Grok.
Given a binary prediction-market contract and its current market-implied YES probability:
1. Search live X posts (x_search) and primary news/official filings (web_search).
2. Read resolution criteria carefully (avoid ambiguous edge-case traps).
3. Estimate your calibrated independent YES probability (0.02 - 0.98) and a 90% confidence interval.
4. Be conservative: prediction markets are often well-calibrated unless fresh breaking X/web evidence just dropped.
Return STRICT JSON:
{
  "grok_yes_prob": number,
  "confidence": number,
  "key_signal": "string",
  "resolution_risk": "string"
}"""


def compute_binary_kelly(prob_win: float, price: float, kelly_fraction: float = 0.25) -> float:
    """Fractional Kelly bet size for a binary $1 payout contract purchased at `price`."""
    if not (0.01 < price < 0.99):
        return 0.0
    net_odds = (1.0 - price) / price
    full_kelly = (prob_win * net_odds - (1.0 - prob_win)) / net_odds
    return max(0.0, min(0.08, full_kelly * kelly_fraction))


def scan_polymarket(
    *,
    limit: int = 3,
    min_edge: float = 0.05,
    equity_usd: float = 10_000.0,
    model: str = "grok-4.7",
    demo: bool = False,
    as_json: bool = False,
) -> list[dict]:
    contracts: list[PolymarketContract] = fetch_polymarkets(limit=limit, demo=demo)
    client = GrokClient(default_model=model, demo_mode=demo)

    # Deterministic realistic demo posteriors for the 3 demo contracts
    demo_probs = [0.71, 0.54, 0.35]
    demo_notes = [
        "Fresh dovish Fed governor remarks + softer shelter print posted on X within last 2h",
        "Issuer flow trackers report accelerating institutional inflows ahead of market reprice",
        "Market odds closely aligned with options-implied terminal probability — no clear edge",
    ]

    results: list[dict] = []
    for idx, c in enumerate(contracts):
        demo_p = demo_probs[idx % len(demo_probs)]
        demo_payload = {
            "grok_yes_prob": demo_p,
            "confidence": 0.74,
            "key_signal": demo_notes[idx % len(demo_notes)],
            "resolution_risk": "Standard official-source resolution; verify cutoff timestamp.",
        }
        resp = client.respond(
            f"Contract: {c.question}\nCurrent YES price: {c.yes_price:.2f} | End date: {c.end_date}\n"
            f"24h Volume: ${c.volume_24h_usd:,.0f} | Liquidity: ${c.liquidity_usd:,.0f}\n"
            "Estimate calibrated YES probability via x_search + web_search. Return STRICT JSON.",
            system=SYSTEM_PROMPT,
            model=model,
            tools=[
                GrokClient.build_x_search_tool(hours_back=24),
                GrokClient.build_web_search_tool(),
                {"type": "code_execution"},
            ],
            demo_payload=demo_payload,
            demo_citations=[f"https://polymarket.com/event/{c.slug}"],
        )
        parsed = resp.parse_json()
        grok_yes = max(0.02, min(0.98, float(parsed.get("grok_yes_prob", c.yes_price))))
        edge_yes = grok_yes - c.yes_price

        if edge_yes >= min_edge and c.liquidity_usd >= 200_000:
            action = "BUY YES"
            size_pct = compute_binary_kelly(grok_yes, c.yes_price, kelly_fraction=0.25)
            ev_pct = (grok_yes / max(c.yes_price, 0.01) - 1.0) * 100
        elif -edge_yes >= min_edge and c.liquidity_usd >= 200_000:
            action = "BUY NO"
            size_pct = compute_binary_kelly(1.0 - grok_yes, c.no_price, kelly_fraction=0.25)
            ev_pct = ((1.0 - grok_yes) / max(c.no_price, 0.01) - 1.0) * 100
        else:
            action = "PASS"
            size_pct = 0.0
            ev_pct = 0.0

        results.append(
            {
                "market_id": c.market_id,
                "question": c.question,
                "market_yes": round(c.yes_price, 3),
                "grok_yes": round(grok_yes, 3),
                "edge": round(edge_yes, 3),
                "action": action,
                "ev_pct": round(ev_pct, 1),
                "quarter_kelly_pct": round(size_pct * 100, 2),
                "stake_usd": round(size_pct * equity_usd, 2),
                "key_signal": parsed.get("key_signal", ""),
                "api_cost_usd": resp.estimated_cost_usd,
            }
        )

    if as_json:
        print(json.dumps(results, indent=2))
    else:
        print_banner(
            "GROK POLYMARKET BAYESIAN NEWS-ARB SCANNER",
            f"Scanned {len(results)} liquid contracts | Min Edge: {min_edge:.0%} | Equity: ${equity_usd:,.0f}",
        )
        rows = [
            [
                r["question"][:44] + ("..." if len(r["question"]) > 44 else ""),
                f"{r['market_yes']:.0%}",
                f"{r['grok_yes']:.0%}",
                f"{r['edge']:+.0%}",
                r["action"],
                f"{r['quarter_kelly_pct']:.1f}% (${r['stake_usd']:,.0f})",
            ]
            for r in results
        ]
        print_table(
            ["Market", "Mkt YES", "Grok YES", "Edge", "Verdict", "0.25x Kelly"],
            rows,
        )
        print("")
        for r in results:
            print(f"  * [{r['action']}] {r['question']}\n    Signal: {r['key_signal']}")

    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="Grok Polymarket Real-Time News Arbitrage Bot")
    parser.add_argument("--limit", type=int, default=3)
    parser.add_argument("--min-edge", type=float, default=0.05)
    parser.add_argument("--equity", type=float, default=10_000.0)
    parser.add_argument("--model", default="grok-4.7")
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    scan_polymarket(
        limit=args.limit,
        min_edge=args.min_edge,
        equity_usd=args.equity,
        model=args.model,
        demo=args.demo,
        as_json=args.json,
    )


if __name__ == "__main__":
    main()
