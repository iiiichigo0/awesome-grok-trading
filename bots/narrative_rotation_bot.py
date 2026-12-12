#!/usr/bin/env python3
"""Bot 5: CT Narrative Velocity & Sector Rotation Bot (`narrative_rotation_bot.py`).

Uses Grok's native `x_search` to rank Crypto Twitter narrative acceleration across
key sectors (AI Agents, Perp DEXs, L1/L2, DePIN, RWA, Memes), separates early
organic builder/whale momentum from late blow-off retail mania, and outputs a
cross-sectional long/short sector rotation basket.

Examples:
    python bots/narrative_rotation_bot.py --demo --dry-run
    python bots/narrative_rotation_bot.py --model grok-4.3 --top 3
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

SECTORS = [
    {"sector": "Perp DEXs", "leaders": ["HYPE", "DYDX", "GMX"]},
    {"sector": "AI Agents", "leaders": ["TAO", "VIRTUAL", "RENDER"]},
    {"sector": "High-Speed L1", "leaders": ["SOL", "SUI", "SEI"]},
    {"sector": "RWA & Stablecoins", "leaders": ["ONDO", "ENA", "MKR"]},
    {"sector": "DePIN", "leaders": ["HNT", "AKT", "FIL"]},
    {"sector": "Large-Cap Memes", "leaders": ["DOGE", "PEPE", "WIF"]},
]

SYSTEM_PROMPT = """You are a crypto narrative-velocity & cross-sectional rotation quant using x_search.
For each provided sector, scan X posts over the last 48 hours and assign:
- velocity_z: mention acceleration vs 7-day baseline (-2.0 to +4.0)
- quality_ratio: fraction of high-signal builder/analyst/on-chain accounts vs pure shill/bot accounts (0.0-1.0)
- lifecycle_stage: "IGNITION" | "EXPANSION" | "CROWDED_TOP" | "DECAY"
- lead_ticker: strongest relative-strength liquid ticker in the sector
- catalyst: concise 1-sentence reason

Rule: Best LONGs are IGNITION/EXPANSION with velocity_z > 1.2 and quality_ratio > 0.60.
Avoid or hedge CROWDED_TOP (quality_ratio < 0.35 + extreme shill spam).
Return STRICT JSON: {"sectors": [ ... ]}"""


def run_rotation_scan(
    *,
    model: str = "grok-4.3",
    top_n: int = 2,
    demo: bool = False,
    as_json: bool = False,
) -> dict:
    client = GrokClient(default_model=model, demo_mode=demo)

    demo_payload = {
        "sectors": [
            {
                "sector": "Perp DEXs",
                "lead_ticker": "HYPE",
                "velocity_z": 2.65,
                "quality_ratio": 0.78,
                "lifecycle_stage": "EXPANSION",
                "catalyst": "Record on-chain perp volume share + fee-buyback threads trending among quant accounts",
            },
            {
                "sector": "AI Agents",
                "lead_ticker": "TAO",
                "velocity_z": 2.10,
                "quality_ratio": 0.71,
                "lifecycle_stage": "IGNITION",
                "catalyst": "New open-source autonomous trading agents & Grok/subnet integrations sparking builder velocity",
            },
            {
                "sector": "RWA & Stablecoins",
                "lead_ticker": "ENA",
                "velocity_z": 1.35,
                "quality_ratio": 0.80,
                "lifecycle_stage": "IGNITION",
                "catalyst": "Yield-bearing stablecoin TVL hitting new ATHs with institutional custody announcements",
            },
            {
                "sector": "High-Speed L1",
                "lead_ticker": "SOL",
                "velocity_z": 0.90,
                "quality_ratio": 0.66,
                "lifecycle_stage": "EXPANSION",
                "catalyst": "Steady DEX fee revenue but less fresh narrative acceleration than Perp DEXs",
            },
            {
                "sector": "DePIN",
                "lead_ticker": "AKT",
                "velocity_z": -0.35,
                "quality_ratio": 0.58,
                "lifecycle_stage": "DECAY",
                "catalyst": "Low CT mindshare; capital rotating into higher-beta AI/Perp themes",
            },
            {
                "sector": "Large-Cap Memes",
                "lead_ticker": "PEPE",
                "velocity_z": 3.10,
                "quality_ratio": 0.28,
                "lifecycle_stage": "CROWDED_TOP",
                "catalyst": "Spike dominated by giveaway bots & retail moon-call engagement farming — fade/avoid",
            },
        ]
    }

    prompt = (
        f"Score X narrative velocity, signal-to-shill quality ratio, and lifecycle stage for these sectors:\n"
        f"{json.dumps(SECTORS, indent=2)}\nReturn STRICT JSON."
    )
    resp = client.respond(
        prompt,
        system=SYSTEM_PROMPT,
        model=model,
        tools=[GrokClient.build_x_search_tool(hours_back=48)],
        demo_payload=demo_payload,
        demo_citations=["https://x.com/explore"],
    )
    parsed = resp.parse_json()
    scored = parsed.get("sectors", [])

    # Rank by composite alpha score = velocity_z * quality_ratio, penalizing CROWDED_TOP
    for item in scored:
        stage_mult = {
            "IGNITION": 1.20,
            "EXPANSION": 1.00,
            "DECAY": 0.40,
            "CROWDED_TOP": -0.50,
        }.get(item.get("lifecycle_stage", "DECAY"), 0.5)
        item["alpha_score"] = round(
            float(item.get("velocity_z", 0.0)) * float(item.get("quality_ratio", 0.5)) * stage_mult,
            2,
        )
        item["allocation"] = "NEUTRAL"

    scored.sort(key=lambda x: x["alpha_score"], reverse=True)
    for item in scored[:top_n]:
        if item["alpha_score"] > 0.8:
            item["allocation"] = "OVERWEIGHT (LONG)"
    for item in scored:
        if item.get("lifecycle_stage") == "CROWDED_TOP" or item["alpha_score"] < 0:
            item["allocation"] = "AVOID / HEDGE SHORT"

    output = {
        "model": resp.model,
        "estimated_api_cost_usd": resp.estimated_cost_usd,
        "rankings": scored,
    }

    if as_json:
        print(json.dumps(output, indent=2))
    else:
        print_banner(
            "GROK CT NARRATIVE VELOCITY & SECTOR ROTATION BOT",
            f"Model: {resp.model} | Est Cost: ${resp.estimated_cost_usd:.4f}",
        )
        rows = [
            [
                s["sector"],
                s["lead_ticker"],
                f"{s['velocity_z']:+.2f}s",
                f"{s['quality_ratio']:.0%}",
                s["lifecycle_stage"],
                f"{s['alpha_score']:+.2f}",
                s["allocation"],
            ]
            for s in scored
        ]
        print_table(
            ["Sector", "Leader", "Vel Z", "Quality", "Stage", "Score", "Action"],
            rows,
        )
        print("\nTop Catalysts:")
        for s in scored[:3]:
            print(f"  * {s['sector']} ({s['lead_ticker']}): {s['catalyst']}")

    return output


def main() -> None:
    parser = argparse.ArgumentParser(description="Grok CT Narrative Velocity & Sector Rotation Bot")
    parser.add_argument("--model", default="grok-4.3")
    parser.add_argument("--top", type=int, default=2, help="Number of overweight sectors")
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    run_rotation_scan(model=args.model, top_n=args.top, demo=args.demo, as_json=args.json)


if __name__ == "__main__":
    main()
