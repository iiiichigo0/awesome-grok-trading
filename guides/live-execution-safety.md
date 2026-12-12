# Live Execution Safety & Hardening Checklist

**Rule #0:** Never let an LLM directly hold raw withdrawal permissions or send unverified market orders. Every bot in `grok-trading` defaults to **`--dry-run` / local paper ledger** and enforces **19 deterministic Python risk rules** (`core/risk_engine.py`) that Grok cannot override.

---

## The 19 Deterministic Risk Rules (`core/risk_engine.py`)

| ID | Rule | Default Limit | Action on Breach |
|---|---|---|---|
| `R01` | Daily Loss Kill-Switch | `-3.0%` daily PnL | `HARD_BLOCK` (halts new trades for the day) |
| `R02` | Peak-to-Trough Drawdown Kill-Switch | `-12.0%` from equity peak | `HARD_BLOCK` (full desk freeze) |
| `R03` | Single-Position Size Cap | `10.0%` equity notional | `RESIZE` (`GO_SMALLER`) |
| `R04` | Portfolio Gross Exposure Cap | `60.0%` total notional | `RESIZE` / `HARD_BLOCK` |
| `R05` | Sector Concentration Cap | `30.0%` in one sector | `RESIZE` / `HARD_BLOCK` |
| `R06` | Leverage Ceiling | `3.0x` max | `HARD_BLOCK` |
| `R07` | Max Equity Risk-At-Stop | `1.5%` loss if SL hits | `RESIZE` |
| `R08` | Quarter-Kelly Sizing Cap | `<= 0.25x` full Kelly | `RESIZE` / `HARD_BLOCK` if EV <= 0 |
| `R09` | Minimum Confidence Floor | `>= 0.58` | `HARD_BLOCK` |
| `R10` | Reward-to-Risk & SL/TP Geometry | `>= 1.50R` + valid side geometry | `HARD_BLOCK` |
| `R11` | Max Stop-Loss Width | `<= 12.0%` | `HARD_BLOCK` |
| `R12` | Min Stop-Loss Width (Noise Floor) | `>= 0.4%` | `HARD_BLOCK` |
| `R13` | 24h Liquidity Floor | `>= $1,000,000` volume | `HARD_BLOCK` |
| `R14` | Bid-Ask Spread Guard | `<= 25 bps` | `HARD_BLOCK` |
| `R15` | Adverse Funding Rate Cap | `<= 0.10%` / 8h against side | `HARD_BLOCK` |
| `R16` | Volatility Circuit Breaker | `ATR(14) <= 15%` | `RESIZE` (50%) / `HARD_BLOCK` (>24%) |
| `R17` | Signal Freshness Guard | Age `<= 300s` | `HARD_BLOCK` |
| `R18` | Concurrent Positions & Duplicate Guard | `<= 6` open, no duplicate ticker | `HARD_BLOCK` |
| `R19` | Explicit Live-Trading Arm Gate | `LIVE_TRADING_ARMED=true` required | `HARD_BLOCK` |

---

## Graduation Criteria (Paper → Micro-Live → Scaled)

Do **not** arm live trading until you clear all 5 gates:
1. **30+ calendar days** (or 50+ closed paper trades) logged in `.grok_paper_ledger.json` with positive net Sharpe after realistic fees & slippage.
2. **Zero unhandled crashes** or runaway API billing loops during 7 consecutive days of automated scheduling.
3. **Venue API Key Lock-Down:**
   - **Hyperliquid:** Use a dedicated **API Agent Wallet** (can trade on behalf of main account, **cannot withdraw** funds).
   - **Binance / Bybit:** Enable trade-only permission, **disable withdrawals**, enforce strict **IP whitelist**, and isolate funds inside a dedicated sub-account.
   - **Alpaca:** Graduate from Paper API (`paper-api.alpaca.markets`) to Live API only after validating stop-order bracket fills.
4. **Exchange-Side Hard Stops:** Always attach a native stop-market / trigger order on the exchange itself so your stop executes even if your server loses internet.
5. **Start at 5% Target Size:** Run micro-live ($200–$1,000 dedicated sub-account) for 2 weeks to verify live slippage matches paper assumptions before scaling.
