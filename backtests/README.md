# Backtesting Suite (`backtests/`)

Zero-dependency, strict **lag=1** backtesting engine built to eliminate the most common LLM trading-bot backtest illusions.

## Hard Engine Invariants (`engine.py`)
1. **Strict `lag=1` execution:** Weights generated at bar `t` apply strictly to the return from `t -> t+1`. Zero lookahead leakage.
2. **Realistic friction:** Every trade deducts configurable `fee_bps` + `slippage_bps` (default 10 bps round-trip / 16 bps on pairs) plus perpetual `funding_8h` carry/drag.
3. **Gross vs Net side-by-side:** If a strategy only works before fees, you see it immediately.
4. **In-Sample (65%) vs Out-of-Sample (35%):** Instantly exposes curve-fit parameter mining.

## Quick Run
```bash
# Run all 8 strategies on deterministic synthetic regimes
python backtests/run_all.py --synthetic

# Run any individual strategy on your own historical CSV (open,high,low,close,volume)
python backtests/bt_crypto_trend_vol_target.py --csv data/btcusdt_daily.csv
```

## Included Strategies

| # | Script | Strategy Family | Core Mechanism |
|---|---|---|---|
| 1 | `bt_funding_squeeze.py` | Crypto Perps × X | Contrarian fade when extreme funding aligns with extreme CT sentiment |
| 2 | `bt_x_catalyst_momentum.py` | X Event-Driven | Enters high-velocity catalysts before blow-off + exponential half-life decay exit |
| 3 | `bt_crypto_trend_vol_target.py` | Trend + Risk | Multi-horizon MA alignment scaled dynamically to 35% annualized volatility target |
| 4 | `bt_liquidation_cascade_reversion.py` | Microstructure | Buys forced >4.5% liquidation flushes with volume + panic confirmation |
| 5 | `bt_narrative_rotation.py` | Cross-Sectional | Rotates into highest momentum + velocity sector while penalizing crowded tops |
| 6 | `bt_pairs_stat_arb.py` | Stat-Arb | Market-neutral rolling 30-bar log-ratio Z-score mean reversion |
| 7 | `bt_polymarket_bayes_ev.py` | Prediction Markets | Quarter-Kelly EV simulator with 1% CLOB spread & noisy posterior estimates |
| 8 | `bt_overnight_regime_filter.py` | Macro Regime | Dual-momentum absolute trend filter stepping to cash during bear drawdowns |
