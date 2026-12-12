"""Strict Zero-Lookahead Backtesting Engine (`backtests/engine.py`).

Design invariants enforced on every strategy:
1. Strict lag=1 execution: a signal decided from information available at bar `t`
   earns ONLY the return from bar `t` close to bar `t+1` close (never bar `t` itself).
2. Realistic transaction costs: deducts fee + slippage on every position change `|w[t] - w[t-1]|`.
3. Funding drag/carry: perpetual positions pay or earn `w[t-1] * funding_8h` each bar.
4. Honest reporting: prints BOTH Gross and Net metrics, plus In-Sample (65%) vs Out-of-Sample (35%).
"""

from __future__ import annotations

import csv
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from core.market_data import OHLCVBar


@dataclass
class BacktestMetrics:
    strategy_name: str
    n_bars: int
    total_return_gross: float
    total_return_net: float
    cagr_net: float
    sharpe_gross: float
    sharpe_net: float
    sortino_net: float
    max_drawdown_net: float
    calmar_net: float
    win_rate: float
    profit_factor: float
    avg_turnover_per_bar: float
    is_sharpe_net: float
    oos_sharpe_net: float


def load_csv_ohlcv(path: str | Path) -> list[OHLCVBar]:
    """Load standard OHLCV CSV with columns: open,high,low,close,volume[,funding_8h,x_sentiment,x_velocity]."""
    bars: list[OHLCVBar] = []
    with Path(path).open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for i, row in enumerate(reader):
            norm = {k.strip().lower(): v for k, v in row.items() if k}
            bars.append(
                OHLCVBar(
                    idx=i,
                    open=float(norm["open"]),
                    high=float(norm["high"]),
                    low=float(norm["low"]),
                    close=float(norm["close"]),
                    volume=float(norm.get("volume", 1_000_000.0)),
                    funding_8h=float(norm.get("funding_8h", 0.0)),
                    x_sentiment=float(norm.get("x_sentiment", 0.0)),
                    x_velocity=float(norm.get("x_velocity", 1.0)),
                )
            )
    return bars


def _compute_sharpe(returns: list[float], bars_per_year: float) -> float:
    if len(returns) < 3:
        return 0.0
    mean_r = sum(returns) / len(returns)
    var = sum((r - mean_r) ** 2 for r in returns) / max(len(returns) - 1, 1)
    std = math.sqrt(var)
    if std <= 1e-12:
        return 0.0
    return (mean_r / std) * math.sqrt(bars_per_year)


def _compute_sortino(returns: list[float], bars_per_year: float) -> float:
    if len(returns) < 3:
        return 0.0
    mean_r = sum(returns) / len(returns)
    downside = [min(0.0, r) ** 2 for r in returns]
    dd_dev = math.sqrt(sum(downside) / len(downside))
    if dd_dev <= 1e-12:
        return 0.0
    return (mean_r / dd_dev) * math.sqrt(bars_per_year)


def _equity_and_max_dd(returns: list[float]) -> tuple[float, float]:
    eq = 1.0
    peak = 1.0
    max_dd = 0.0
    for r in returns:
        eq *= max(0.01, 1.0 + r)
        if eq > peak:
            peak = eq
        dd = (peak - eq) / peak
        if dd > max_dd:
            max_dd = dd
    return eq, max_dd


def run_backtest(
    strategy_name: str,
    bars: list[OHLCVBar],
    weight_fn: Callable[[list[OHLCVBar]], list[float]],
    *,
    fee_bps: float = 6.0,
    slippage_bps: float = 4.0,
    bars_per_year: float = 365.0,
    include_funding: bool = True,
    max_leverage: float = 2.0,
) -> BacktestMetrics:
    """Execute a strategy weight vector with strict lag=1 and realistic costs.

    Args:
        weight_fn: Receives `bars` and returns target weights `w[t]` (computed ONLY from
            `bars[:t+1]`). Engine applies `w[t-1]` to bar `t`'s return to guarantee no lookahead.
    """
    if len(bars) < 20:
        raise ValueError("Need at least 20 bars to run a meaningful backtest.")

    raw_weights = weight_fn(bars)
    if len(raw_weights) != len(bars):
        raise ValueError(f"weight_fn returned {len(raw_weights)} weights for {len(bars)} bars.")

    # Clamp weights strictly inside [-max_leverage, +max_leverage]
    weights = [max(-max_leverage, min(max_leverage, float(w))) for w in raw_weights]

    cost_rate = (fee_bps + slippage_bps) / 10_000.0
    gross_rets: list[float] = []
    net_rets: list[float] = []
    turnovers: list[float] = []
    active_rets: list[float] = []

    prev_applied_w = 0.0
    for t in range(1, len(bars)):
        # STRICT LAG=1: weight decided at t-1 is held through return (t-1 -> t)
        w = weights[t - 1]
        bar_ret = (bars[t].close / max(bars[t - 1].close, 1e-9)) - 1.0
        gross = w * bar_ret

        turnover = abs(w - prev_applied_w)
        tx_cost = turnover * cost_rate
        funding_cost = (w * bars[t].funding_8h) if include_funding else 0.0
        net = gross - tx_cost - funding_cost

        gross_rets.append(gross)
        net_rets.append(net)
        turnovers.append(turnover)
        if abs(w) > 1e-6 and abs(net) > 1e-12:
            active_rets.append(net)
        prev_applied_w = w

    eq_gross, _ = _equity_and_max_dd(gross_rets)
    eq_net, max_dd = _equity_and_max_dd(net_rets)
    years = max(len(net_rets) / bars_per_year, 1e-6)
    cagr_net = (eq_net ** (1.0 / years)) - 1.0 if eq_net > 0 else -1.0

    sharpe_gross = _compute_sharpe(gross_rets, bars_per_year)
    sharpe_net = _compute_sharpe(net_rets, bars_per_year)
    sortino_net = _compute_sortino(net_rets, bars_per_year)
    calmar_net = cagr_net / max(max_dd, 1e-6)

    wins = [r for r in active_rets if r > 0]
    losses = [abs(r) for r in active_rets if r < 0]
    win_rate = len(wins) / max(len(active_rets), 1)
    profit_factor = sum(wins) / max(sum(losses), 1e-9)

    split = int(len(net_rets) * 0.65)
    is_sharpe = _compute_sharpe(net_rets[:split], bars_per_year)
    oos_sharpe = _compute_sharpe(net_rets[split:], bars_per_year)

    return BacktestMetrics(
        strategy_name=strategy_name,
        n_bars=len(bars),
        total_return_gross=round((eq_gross - 1.0) * 100.0, 2),
        total_return_net=round((eq_net - 1.0) * 100.0, 2),
        cagr_net=round(cagr_net * 100.0, 2),
        sharpe_gross=round(sharpe_gross, 2),
        sharpe_net=round(sharpe_net, 2),
        sortino_net=round(sortino_net, 2),
        max_drawdown_net=round(max_dd * 100.0, 2),
        calmar_net=round(calmar_net, 2),
        win_rate=round(win_rate * 100.0, 1),
        profit_factor=round(min(profit_factor, 99.9), 2),
        avg_turnover_per_bar=round(sum(turnovers) / max(len(turnovers), 1), 3),
        is_sharpe_net=round(is_sharpe, 2),
        oos_sharpe_net=round(oos_sharpe, 2),
    )


def rolling_mean(values: list[float], idx: int, window: int) -> float:
    start = max(0, idx - window + 1)
    sl = values[start : idx + 1]
    return sum(sl) / max(len(sl), 1)


def rolling_std(values: list[float], idx: int, window: int) -> float:
    start = max(0, idx - window + 1)
    sl = values[start : idx + 1]
    if len(sl) < 2:
        return 0.0
    m = sum(sl) / len(sl)
    return math.sqrt(sum((x - m) ** 2 for x in sl) / (len(sl) - 1))
