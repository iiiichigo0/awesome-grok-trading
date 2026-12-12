"""Typed data models shared across Grok trading bots, risk gates, and paper ledger."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any


class Side(str, Enum):
    LONG = "LONG"
    SHORT = "SHORT"
    FLAT = "FLAT"


class RiskDecision(str, Enum):
    GO = "GO"
    GO_SMALLER = "GO_SMALLER"
    NO_GO = "NO_GO"


@dataclass
class MarketSnapshot:
    """Normalized point-in-time market state for crypto perps, spot, equities, or prediction markets."""

    symbol: str
    venue: str
    price: float
    change_24h_pct: float = 0.0
    volume_24h_usd: float = 0.0
    spread_bps: float = 3.0
    funding_rate_8h: float = 0.0  # e.g. 0.0001 = 0.01% per 8h
    open_interest_usd: float = 0.0
    atr_14_pct: float = 0.025  # 14-period ATR as fraction of price
    bid: float = 0.0
    ask: float = 0.0
    timestamp_utc: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    extra: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class AgentOpinion:
    """Output from a single specialist inside the Grok 4-agent trading committee."""

    agent_name: str  # Captain, Harper, Benjamin, Lucas
    role: str
    stance: Side
    confidence: float  # 0.0 - 1.0
    thesis: str
    key_evidence: list[str] = field(default_factory=list)
    risks: list[str] = field(default_factory=list)


@dataclass
class TradeSignal:
    """Actionable trade proposal emitted by any Grok bot before deterministic risk checks."""

    bot_name: str
    symbol: str
    side: Side
    entry_price: float
    stop_loss: float
    take_profit: float
    confidence: float  # 0.0 - 1.0
    proposed_size_pct: float  # fraction of equity, e.g. 0.05 = 5%
    leverage: float = 1.0
    horizon_hours: float = 24.0
    catalyst: str = ""
    rationale: str = ""
    x_citations: list[str] = field(default_factory=list)
    model_used: str = "grok-4.7"
    estimated_win_prob: float = 0.55
    created_at_utc: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def risk_pct(self) -> float:
        if self.entry_price <= 0 or self.stop_loss <= 0:
            return 0.0
        return abs(self.entry_price - self.stop_loss) / self.entry_price

    @property
    def reward_pct(self) -> float:
        if self.entry_price <= 0 or self.take_profit <= 0:
            return 0.0
        return abs(self.take_profit - self.entry_price) / self.entry_price

    @property
    def reward_to_risk(self) -> float:
        risk = self.risk_pct
        if risk <= 1e-9:
            return 0.0
        return self.reward_pct / risk

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["side"] = self.side.value
        data["risk_pct"] = round(self.risk_pct, 6)
        data["reward_pct"] = round(self.reward_pct, 6)
        data["reward_to_risk"] = round(self.reward_to_risk, 3)
        return data


@dataclass
class RiskCheckResult:
    """Outcome of a single deterministic rule in the 19-rule risk engine."""

    rule_id: str
    rule_name: str
    passed: bool
    severity: str  # "HARD_BLOCK" | "RESIZE" | "INFO"
    detail: str
    suggested_size_pct: float | None = None


@dataclass
class CommitteeVerdict:
    """Final auditable decision combining Grok's analysis with the hard Python risk gate."""

    signal: TradeSignal
    decision: RiskDecision
    approved_size_pct: float
    approved_notional_usd: float
    checks: list[RiskCheckResult] = field(default_factory=list)
    opinions: list[AgentOpinion] = field(default_factory=list)
    citations: list[str] = field(default_factory=list)
    estimated_api_cost_usd: float = 0.0
    summary: str = ""

    @property
    def passed_count(self) -> int:
        return sum(1 for c in self.checks if c.passed)

    @property
    def failed_checks(self) -> list[RiskCheckResult]:
        return [c for c in self.checks if not c.passed]

    def to_dict(self) -> dict[str, Any]:
        return {
            "decision": self.decision.value,
            "approved_size_pct": round(self.approved_size_pct, 6),
            "approved_notional_usd": round(self.approved_notional_usd, 2),
            "rules_passed": f"{self.passed_count}/{len(self.checks)}",
            "summary": self.summary,
            "estimated_api_cost_usd": round(self.estimated_api_cost_usd, 5),
            "signal": self.signal.to_dict(),
            "opinions": [
                {**asdict(o), "stance": o.stance.value} for o in self.opinions
            ],
            "failed_checks": [asdict(c) for c in self.failed_checks],
            "citations": self.citations,
        }


@dataclass
class Position:
    """Open or closed paper-trading position."""

    position_id: str
    symbol: str
    side: Side
    entry_price: float
    notional_usd: float
    leverage: float
    stop_loss: float
    take_profit: float
    opened_at_utc: str
    bot_name: str
    sector: str = "crypto"
    closed_at_utc: str | None = None
    exit_price: float | None = None
    realized_pnl_usd: float = 0.0
    fees_usd: float = 0.0
    status: str = "OPEN"

    def unrealized_pnl(self, mark_price: float) -> float:
        if self.entry_price <= 0:
            return 0.0
        move = (mark_price - self.entry_price) / self.entry_price
        direction = 1.0 if self.side == Side.LONG else -1.0
        return self.notional_usd * move * direction
