"""Paper-Trading Ledger & Execution Simulator.

Tracks equity, open positions, realized PnL, fees, slippage, and drawdown locally in JSON.
Never places live exchange orders unless explicitly wired to a live adapter with LIVE_TRADING_ARMED=true.
"""

from __future__ import annotations

import json
import uuid
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

from core.models import CommitteeVerdict, Position, RiskDecision, Side


class PaperPortfolio:
    """Persistent local paper-trading ledger for testing Grok bots safely."""

    def __init__(
        self,
        state_path: str | Path = ".grok_paper_ledger.json",
        initial_equity_usd: float = 10_000.0,
        fee_bps: float = 6.0,
        slippage_bps: float = 4.0,
    ) -> None:
        self.state_path = Path(state_path)
        self.fee_bps = fee_bps
        self.slippage_bps = slippage_bps
        self.equity_usd = initial_equity_usd
        self.peak_equity_usd = initial_equity_usd
        self.daily_pnl_usd = 0.0
        self.positions: list[Position] = []
        self.history: list[dict] = []

        if self.state_path.exists():
            self._load()

    def _load(self) -> None:
        data = json.loads(self.state_path.read_text(encoding="utf-8"))
        self.equity_usd = float(data.get("equity_usd", self.equity_usd))
        self.peak_equity_usd = float(data.get("peak_equity_usd", self.equity_usd))
        self.daily_pnl_usd = float(data.get("daily_pnl_usd", 0.0))
        self.positions = [
            Position(**{**p, "side": Side(p["side"])})
            for p in data.get("positions", [])
        ]
        self.history = data.get("history", [])

    def save(self) -> None:
        payload = {
            "equity_usd": round(self.equity_usd, 2),
            "peak_equity_usd": round(self.peak_equity_usd, 2),
            "daily_pnl_usd": round(self.daily_pnl_usd, 2),
            "updated_at_utc": datetime.now(timezone.utc).isoformat(),
            "positions": [
                {**asdict(p), "side": p.side.value} for p in self.positions
            ],
            "history": self.history[-200:],
        }
        self.state_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def execute_paper(
        self,
        verdict: CommitteeVerdict,
        sector: str = "crypto",
        persist: bool = True,
    ) -> Position | None:
        """Open a simulated paper position if RiskEngine approved GO or GO_SMALLER."""
        if verdict.decision == RiskDecision.NO_GO or verdict.approved_notional_usd <= 0:
            return None

        sig = verdict.signal
        slip = self.slippage_bps / 10_000.0
        fill_price = (
            sig.entry_price * (1 + slip)
            if sig.side == Side.LONG
            else sig.entry_price * (1 - slip)
        )
        entry_fee = verdict.approved_notional_usd * (self.fee_bps / 10_000.0)
        self.equity_usd -= entry_fee
        self.daily_pnl_usd -= entry_fee

        pos = Position(
            position_id=f"paper-{uuid.uuid4().hex[:8]}",
            symbol=sig.symbol,
            side=sig.side,
            entry_price=round(fill_price, 6),
            notional_usd=round(verdict.approved_notional_usd, 2),
            leverage=sig.leverage,
            stop_loss=sig.stop_loss,
            take_profit=sig.take_profit,
            opened_at_utc=datetime.now(timezone.utc).isoformat(),
            bot_name=sig.bot_name,
            sector=sector,
            fees_usd=round(entry_fee, 4),
            status="OPEN",
        )
        self.positions.append(pos)
        self.history.append(
            {
                "event": "OPEN",
                "position_id": pos.position_id,
                "symbol": pos.symbol,
                "side": pos.side.value,
                "fill_price": pos.entry_price,
                "notional_usd": pos.notional_usd,
                "fee_usd": pos.fees_usd,
                "bot": pos.bot_name,
                "ts": pos.opened_at_utc,
            }
        )
        if persist:
            self.save()
        return pos

    def close_position(
        self, position_id: str, exit_price: float, persist: bool = True
    ) -> Position | None:
        """Close an open paper position and book realized PnL after exit slippage & fees."""
        for pos in self.positions:
            if pos.position_id == position_id and pos.status == "OPEN":
                slip = self.slippage_bps / 10_000.0
                net_exit = (
                    exit_price * (1 - slip)
                    if pos.side == Side.LONG
                    else exit_price * (1 + slip)
                )
                gross_pnl = pos.unrealized_pnl(net_exit)
                exit_fee = pos.notional_usd * (self.fee_bps / 10_000.0)
                net_pnl = gross_pnl - exit_fee

                pos.exit_price = round(net_exit, 6)
                pos.closed_at_utc = datetime.now(timezone.utc).isoformat()
                pos.realized_pnl_usd = round(net_pnl, 4)
                pos.fees_usd = round(pos.fees_usd + exit_fee, 4)
                pos.status = "CLOSED"

                self.equity_usd += net_pnl
                self.daily_pnl_usd += net_pnl
                self.peak_equity_usd = max(self.peak_equity_usd, self.equity_usd)
                self.history.append(
                    {
                        "event": "CLOSE",
                        "position_id": pos.position_id,
                        "symbol": pos.symbol,
                        "exit_price": pos.exit_price,
                        "net_pnl_usd": pos.realized_pnl_usd,
                        "equity_after": round(self.equity_usd, 2),
                        "ts": pos.closed_at_utc,
                    }
                )
                if persist:
                    self.save()
                return pos
        return None
