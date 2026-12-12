"""Deterministic 19-Rule Risk Engine.

Hard Python guardrails inspired by institutional prop-desk risk limits.
The LLM (Grok) proposes a signal; THIS module alone decides GO / GO_SMALLER / NO_GO.
No prompt injection or model hallucination can override these checks.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from datetime import datetime, timezone

from core.models import (
    MarketSnapshot,
    Position,
    RiskCheckResult,
    RiskDecision,
    Side,
    TradeSignal,
)


@dataclass
class RiskConfig:
    """Institutional risk parameters — tune in .env or override per mandate."""

    # Capital & loss limits
    equity_usd: float = 10_000.0
    daily_pnl_usd: float = 0.0
    peak_equity_usd: float = 10_000.0
    max_daily_loss_pct: float = 0.03          # R01: 3% daily stop
    max_drawdown_pct: float = 0.12            # R02: 12% peak-to-trough kill-switch

    # Position sizing & leverage
    max_single_position_pct: float = 0.10     # R03: max 10% notional per trade
    max_gross_exposure_pct: float = 0.60      # R04: max 60% gross exposure
    max_sector_exposure_pct: float = 0.30     # R05: max 30% in same sector/theme
    max_leverage: float = 3.0                 # R06: hard 3x leverage ceiling
    max_risk_per_trade_pct: float = 0.015     # R07: max 1.5% equity lost if SL hits
    kelly_fraction_cap: float = 0.25          # R08: quarter-Kelly ceiling

    # Trade quality & structure
    min_confidence: float = 0.58              # R09: minimum Grok committee confidence
    min_reward_to_risk: float = 1.50          # R10: minimum 1.5R reward/risk
    max_stop_distance_pct: float = 0.12       # R11: reject ultra-wide >12% stops
    min_stop_distance_pct: float = 0.004      # R12: reject noise-tight <0.4% stops

    # Market microstructure & derivatives health
    min_24h_volume_usd: float = 1_000_000.0   # R13: liquidity floor ($1M 24h vol)
    max_spread_bps: float = 25.0              # R14: reject illiquid >25 bps spread
    max_adverse_funding_8h: float = 0.0010    # R15: don't pay >0.10% / 8h funding
    max_volatility_atr_pct: float = 0.15      # R16: volatility circuit breaker

    # Operational & live safety
    max_signal_age_seconds: int = 300         # R17: stale signal guard (5 min)
    max_open_positions: int = 6               # R18: slot cap
    require_live_arm_for_live: bool = True    # R19: explicit LIVE_TRADING_ARMED gate

    # Contextual state
    open_positions: list[Position] = field(default_factory=list)
    signal_sector: str = "crypto"
    live_mode: bool = False


class RiskEngine:
    """Evaluates all 19 deterministic risk rules and outputs an auditable verdict."""

    def __init__(self, config: RiskConfig | None = None) -> None:
        self.cfg = config or RiskConfig()

    def evaluate(
        self,
        signal: TradeSignal,
        market: MarketSnapshot,
    ) -> tuple[RiskDecision, float, float, list[RiskCheckResult]]:
        """Run all 19 rules.

        Returns:
            (decision, approved_size_pct, approved_notional_usd, checks)
        """
        checks: list[RiskCheckResult] = []
        cfg = self.cfg

        # Flat signals pass trivially as NO_GO (no trade opened)
        if signal.side == Side.FLAT:
            checks.append(
                RiskCheckResult(
                    rule_id="R00",
                    rule_name="Directional Signal Required",
                    passed=False,
                    severity="HARD_BLOCK",
                    detail="Committee returned FLAT — capital preserved on sidelines.",
                )
            )
            return RiskDecision.NO_GO, 0.0, 0.0, checks

        # --- R01: Daily Loss Kill-Switch ---
        daily_loss_pct = max(0.0, -cfg.daily_pnl_usd / max(cfg.equity_usd, 1e-9))
        r01 = daily_loss_pct < cfg.max_daily_loss_pct
        checks.append(
            RiskCheckResult(
                "R01",
                "Daily Loss Kill-Switch",
                r01,
                "HARD_BLOCK",
                f"Daily loss {daily_loss_pct:.2%} vs limit {cfg.max_daily_loss_pct:.2%}",
            )
        )

        # --- R02: Peak-to-Trough Drawdown Kill-Switch ---
        dd_pct = max(
            0.0, (cfg.peak_equity_usd - cfg.equity_usd) / max(cfg.peak_equity_usd, 1e-9)
        )
        r02 = dd_pct < cfg.max_drawdown_pct
        checks.append(
            RiskCheckResult(
                "R02",
                "Max Drawdown Kill-Switch",
                r02,
                "HARD_BLOCK",
                f"Drawdown {dd_pct:.2%} vs limit {cfg.max_drawdown_pct:.2%}",
            )
        )

        # --- R03: Single-Position Size Ceiling (RESIZE) ---
        r03 = signal.proposed_size_pct <= cfg.max_single_position_pct
        checks.append(
            RiskCheckResult(
                "R03",
                "Single-Position Cap",
                r03,
                "RESIZE",
                f"Proposed {signal.proposed_size_pct:.2%} vs cap {cfg.max_single_position_pct:.2%}",
                suggested_size_pct=min(signal.proposed_size_pct, cfg.max_single_position_pct),
            )
        )

        # --- R04: Portfolio Gross Exposure Cap ---
        current_gross = sum(
            p.notional_usd for p in cfg.open_positions if p.status == "OPEN"
        )
        current_gross_pct = current_gross / max(cfg.equity_usd, 1e-9)
        remaining_gross_pct = max(0.0, cfg.max_gross_exposure_pct - current_gross_pct)
        r04 = (current_gross_pct + signal.proposed_size_pct) <= cfg.max_gross_exposure_pct
        checks.append(
            RiskCheckResult(
                "R04",
                "Gross Exposure Cap",
                r04,
                "RESIZE" if remaining_gross_pct > 0.01 else "HARD_BLOCK",
                f"Current gross {current_gross_pct:.2%} + proposed {signal.proposed_size_pct:.2%} vs {cfg.max_gross_exposure_pct:.2%}",
                suggested_size_pct=remaining_gross_pct,
            )
        )

        # --- R05: Sector Concentration Cap ---
        sector_gross = sum(
            p.notional_usd
            for p in cfg.open_positions
            if p.status == "OPEN" and p.sector == cfg.signal_sector
        )
        sector_pct = sector_gross / max(cfg.equity_usd, 1e-9)
        remaining_sector_pct = max(0.0, cfg.max_sector_exposure_pct - sector_pct)
        r05 = (sector_pct + signal.proposed_size_pct) <= cfg.max_sector_exposure_pct
        checks.append(
            RiskCheckResult(
                "R05",
                "Sector Concentration Cap",
                r05,
                "RESIZE" if remaining_sector_pct > 0.01 else "HARD_BLOCK",
                f"Sector '{cfg.signal_sector}' exposure {sector_pct:.2%} + {signal.proposed_size_pct:.2%} vs {cfg.max_sector_exposure_pct:.2%}",
                suggested_size_pct=remaining_sector_pct,
            )
        )

        # --- R06: Leverage Ceiling ---
        r06 = 0.0 < signal.leverage <= cfg.max_leverage
        checks.append(
            RiskCheckResult(
                "R06",
                "Leverage Ceiling",
                r06,
                "HARD_BLOCK",
                f"Requested {signal.leverage:.2f}x vs max {cfg.max_leverage:.2f}x",
            )
        )

        # --- R07: Max Risk Per Trade (Equity at Stop-Loss) ---
        stop_dist = signal.risk_pct
        eq_risk_at_stop = signal.proposed_size_pct * stop_dist
        max_size_for_stop = (
            cfg.max_risk_per_trade_pct / stop_dist if stop_dist > 1e-6 else 0.0
        )
        r07 = stop_dist > 0 and eq_risk_at_stop <= cfg.max_risk_per_trade_pct
        checks.append(
            RiskCheckResult(
                "R07",
                "Equity Risk-At-Stop Cap",
                r07,
                "RESIZE" if stop_dist > 0 else "HARD_BLOCK",
                f"Loss at SL {eq_risk_at_stop:.2%} vs cap {cfg.max_risk_per_trade_pct:.2%}",
                suggested_size_pct=max_size_for_stop if stop_dist > 0 else 0.0,
            )
        )

        # --- R08: Fractional-Kelly Ceiling ---
        p_win = min(max(signal.estimated_win_prob, 0.01), 0.99)
        rr = max(signal.reward_to_risk, 0.0)
        full_kelly = (p_win * rr - (1.0 - p_win)) / rr if rr > 1e-6 else -1.0
        capped_kelly = max(0.0, full_kelly * cfg.kelly_fraction_cap)
        r08 = full_kelly > 0 and signal.proposed_size_pct <= capped_kelly
        checks.append(
            RiskCheckResult(
                "R08",
                "Quarter-Kelly Sizing Cap",
                r08,
                "HARD_BLOCK" if full_kelly <= 0 else "RESIZE",
                f"p={p_win:.2f}, R:R={rr:.2f} -> full Kelly {full_kelly:.2%}, 0.25x cap {capped_kelly:.2%}",
                suggested_size_pct=capped_kelly,
            )
        )

        # --- R09: Confidence Floor ---
        r09 = signal.confidence >= cfg.min_confidence
        checks.append(
            RiskCheckResult(
                "R09",
                "Minimum Confidence Floor",
                r09,
                "HARD_BLOCK",
                f"Confidence {signal.confidence:.2f} vs floor {cfg.min_confidence:.2f}",
            )
        )

        # --- R10: Minimum Reward-to-Risk & Directional Geometry ---
        geom_ok = (
            (signal.side == Side.LONG and signal.stop_loss < signal.entry_price < signal.take_profit)
            or (signal.side == Side.SHORT and signal.take_profit < signal.entry_price < signal.stop_loss)
        )
        r10 = geom_ok and signal.reward_to_risk >= cfg.min_reward_to_risk
        checks.append(
            RiskCheckResult(
                "R10",
                "Reward-to-Risk & Stop/TP Geometry",
                r10,
                "HARD_BLOCK",
                f"Geometry={'OK' if geom_ok else 'INVALID'}, R:R={signal.reward_to_risk:.2f} vs min {cfg.min_reward_to_risk:.2f}",
            )
        )

        # --- R11: Max Stop Distance ---
        r11 = stop_dist <= cfg.max_stop_distance_pct
        checks.append(
            RiskCheckResult(
                "R11",
                "Max Stop-Loss Width",
                r11,
                "HARD_BLOCK",
                f"Stop width {stop_dist:.2%} vs max {cfg.max_stop_distance_pct:.2%}",
            )
        )

        # --- R12: Min Stop Distance (Noise Floor) ---
        r12 = stop_dist >= cfg.min_stop_distance_pct
        checks.append(
            RiskCheckResult(
                "R12",
                "Min Stop-Loss Width (Noise Floor)",
                r12,
                "HARD_BLOCK",
                f"Stop width {stop_dist:.2%} vs min {cfg.min_stop_distance_pct:.2%}",
            )
        )

        # --- R13: Liquidity Floor (24h Volume) ---
        r13 = market.volume_24h_usd >= cfg.min_24h_volume_usd
        checks.append(
            RiskCheckResult(
                "R13",
                "24h Liquidity Floor",
                r13,
                "HARD_BLOCK",
                f"24h vol ${market.volume_24h_usd:,.0f} vs floor ${cfg.min_24h_volume_usd:,.0f}",
            )
        )

        # --- R14: Bid-Ask Spread Guard ---
        r14 = market.spread_bps <= cfg.max_spread_bps
        checks.append(
            RiskCheckResult(
                "R14",
                "Bid-Ask Spread Guard",
                r14,
                "HARD_BLOCK",
                f"Spread {market.spread_bps:.1f} bps vs max {cfg.max_spread_bps:.1f} bps",
            )
        )

        # --- R15: Adverse Perpetual Funding Rate Cap ---
        adverse_funding = (
            market.funding_rate_8h if signal.side == Side.LONG else -market.funding_rate_8h
        )
        r15 = adverse_funding <= cfg.max_adverse_funding_8h
        checks.append(
            RiskCheckResult(
                "R15",
                "Adverse Funding Rate Cap",
                r15,
                "HARD_BLOCK",
                f"Adverse 8h funding {adverse_funding:.4%} vs max {cfg.max_adverse_funding_8h:.4%}",
            )
        )

        # --- R16: Volatility Circuit Breaker ---
        vol_ok = market.atr_14_pct <= cfg.max_volatility_atr_pct
        vol_resized = signal.proposed_size_pct * 0.5 if not vol_ok else signal.proposed_size_pct
        checks.append(
            RiskCheckResult(
                "R16",
                "Volatility Circuit Breaker",
                vol_ok,
                "RESIZE" if market.atr_14_pct <= cfg.max_volatility_atr_pct * 1.6 else "HARD_BLOCK",
                f"ATR(14) {market.atr_14_pct:.2%} vs ceiling {cfg.max_volatility_atr_pct:.2%}",
                suggested_size_pct=vol_resized,
            )
        )

        # --- R17: Signal Freshness Guard ---
        try:
            sig_ts = datetime.fromisoformat(signal.created_at_utc.replace("Z", "+00:00"))
            age_sec = (datetime.now(timezone.utc) - sig_ts).total_seconds()
        except ValueError:
            age_sec = 999999.0
        r17 = -60.0 <= age_sec <= cfg.max_signal_age_seconds
        checks.append(
            RiskCheckResult(
                "R17",
                "Signal Freshness Guard",
                r17,
                "HARD_BLOCK",
                f"Signal age {age_sec:.0f}s vs max {cfg.max_signal_age_seconds}s",
            )
        )

        # --- R18: Max Concurrent Positions & Duplicate Symbol Guard ---
        open_pos = [p for p in cfg.open_positions if p.status == "OPEN"]
        already_open = any(p.symbol.upper() == signal.symbol.upper() for p in open_pos)
        r18 = (len(open_pos) < cfg.max_open_positions) and not already_open
        checks.append(
            RiskCheckResult(
                "R18",
                "Concurrent Positions & Duplicate Guard",
                r18,
                "HARD_BLOCK",
                f"Open {len(open_pos)}/{cfg.max_open_positions}, duplicate_symbol={already_open}",
            )
        )

        # --- R19: Live Execution Arm Gate ---
        live_armed = os.getenv("LIVE_TRADING_ARMED", "false").strip().lower() == "true"
        r19 = (not cfg.live_mode) or (not cfg.require_live_arm_for_live) or live_armed
        checks.append(
            RiskCheckResult(
                "R19",
                "Explicit Live-Trading Arm Gate",
                r19,
                "HARD_BLOCK",
                "Paper/dry-run mode" if not cfg.live_mode else f"LIVE_TRADING_ARMED={live_armed}",
            )
        )

        # --- Aggregate Final Verdict ---
        hard_blocks = [c for c in checks if not c.passed and c.severity == "HARD_BLOCK"]
        if hard_blocks:
            return RiskDecision.NO_GO, 0.0, 0.0, checks

        approved_size = signal.proposed_size_pct
        resized = False
        for c in checks:
            if not c.passed and c.severity == "RESIZE" and c.suggested_size_pct is not None:
                approved_size = min(approved_size, max(0.0, c.suggested_size_pct))
                resized = True

        if approved_size < 0.005:  # Below 0.5% equity is not worth fee drag
            return RiskDecision.NO_GO, 0.0, 0.0, checks

        approved_notional = approved_size * cfg.equity_usd
        decision = RiskDecision.GO_SMALLER if resized else RiskDecision.GO
        return decision, approved_size, approved_notional, checks
