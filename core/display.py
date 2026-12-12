"""Zero-dependency terminal display helpers for crisp Grok Trading Bot output."""

from __future__ import annotations

import json
import sys
from typing import Any

from core.models import CommitteeVerdict, MarketSnapshot, RiskDecision


def _safe_print(text: str) -> None:
    """Print safely even on Windows consoles with legacy codepages."""
    try:
        print(text)
    except UnicodeEncodeError:
        enc = sys.stdout.encoding or "utf-8"
        print(text.encode(enc, errors="replace").decode(enc, errors="replace"))


def print_banner(title: str, subtitle: str) -> None:
    width = max(len(title), len(subtitle), 62) + 4
    border = "=" * width
    _safe_print(border)
    _safe_print(f"  {title}")
    _safe_print(f"  {subtitle}")
    _safe_print(border)


def print_market_snapshot(m: MarketSnapshot) -> None:
    funding_ann = m.funding_rate_8h * 3 * 365 * 100
    _safe_print(
        f"[MARKET] {m.symbol} @ ${m.price:,.2f} ({m.change_24h_pct:+.2f}% 24h) | "
        f"Venue: {m.venue}"
    )
    _safe_print(
        f"         24h Vol: ${m.volume_24h_usd:,.0f} | Spread: {m.spread_bps:.1f} bps | "
        f"8h Funding: {m.funding_rate_8h:+.4%} ({funding_ann:+.1f}% APR) | ATR14: {m.atr_14_pct:.2%}"
    )


def print_verdict(verdict: CommitteeVerdict, as_json: bool = False) -> None:
    if as_json:
        _safe_print(json.dumps(verdict.to_dict(), indent=2))
        return

    sig = verdict.signal
    tag = {
        RiskDecision.GO: "[GO]",
        RiskDecision.GO_SMALLER: "[GO SMALLER]",
        RiskDecision.NO_GO: "[NO-GO]",
    }[verdict.decision]

    _safe_print("")
    if verdict.opinions:
        _safe_print("--- GROK 4-AGENT COMMITTEE DEBATE ---")
        for op in verdict.opinions:
            _safe_print(
                f"  * {op.agent_name} ({op.role}) -> {op.stance.value} "
                f"(conf {op.confidence:.0%}): {op.thesis}"
            )
            for ev in op.key_evidence[:2]:
                _safe_print(f"      + {ev}")
            for rk in op.risks[:1]:
                _safe_print(f"      ! Risk: {rk}")

    _safe_print("")
    _safe_print("--- PROPOSED SIGNAL ---")
    _safe_print(
        f"  Bot: {sig.bot_name} | Model: {sig.model_used} | Side: {sig.side.value} {sig.symbol}"
    )
    _safe_print(
        f"  Entry: ${sig.entry_price:,.4f} | SL: ${sig.stop_loss:,.4f} ({sig.risk_pct:.2%}) | "
        f"TP: ${sig.take_profit:,.4f} ({sig.reward_pct:.2%}) | R:R = {sig.reward_to_risk:.2f}x"
    )
    _safe_print(
        f"  Confidence: {sig.confidence:.0%} | Est Win Prob: {sig.estimated_win_prob:.0%} | "
        f"Proposed Size: {sig.proposed_size_pct:.2%} ({sig.leverage:.1f}x)"
    )
    if sig.catalyst:
        _safe_print(f"  Catalyst: {sig.catalyst}")
    if sig.rationale:
        _safe_print(f"  Rationale: {sig.rationale}")

    _safe_print("")
    _safe_print(f"--- 19-RULE DETERMINISTIC RISK GATE ({verdict.passed_count}/{len(verdict.checks)} PASSED) ---")
    if verdict.failed_checks:
        for chk in verdict.failed_checks:
            _safe_print(f"  [{chk.severity}] {chk.rule_id} {chk.rule_name}: {chk.detail}")
    else:
        _safe_print("  All 19 hard risk rules passed.")

    _safe_print("")
    _safe_print(
        f">>> FINAL VERDICT: {tag} | Approved Size: {verdict.approved_size_pct:.2%} "
        f"(${verdict.approved_notional_usd:,.2f}) | Est API Cost: ${verdict.estimated_api_cost_usd:.4f}"
    )
    if verdict.citations:
        _safe_print("  Citations:")
        for c in verdict.citations[:5]:
            _safe_print(f"    - {c}")
    _safe_print("-" * 70)


def print_table(headers: list[str], rows: list[list[Any]]) -> None:
    str_rows = [[str(cell) for cell in row] for row in rows]
    widths = [len(h) for h in headers]
    for row in str_rows:
        for i, cell in enumerate(row):
            widths[i] = max(widths[i], len(cell))

    fmt = " | ".join(f"{{:<{w}}}" for w in widths)
    sep = "-+-".join("-" * w for w in widths)
    _safe_print(fmt.format(*headers))
    _safe_print(sep)
    for row in str_rows:
        _safe_print(fmt.format(*row))
