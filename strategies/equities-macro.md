# Equities & Macro Strategies (4 Playbooks)

Grok's combination of `x_search` (earnings-call live commentary, unusual options alerts, breaking corporate filings) and `web_search` (SEC EDGAR, Fed statements, analyst notes) adapts seamlessly to liquid US equities and ETFs via Alpaca paper/live execution.

---

### 17. Post-Earnings Announcement Drift (PEAD) × X Tone Filter
- **Universe:** Liquid S&P 500 / Nasdaq-100 leaders (NVDA, AAPL, MSFT, META, AMZN, TSLA, AMD).
- **Signal:** Headline EPS beat/miss is priced in within milliseconds, but **management guidance nuance** and **forward margin commentary** drift over 3–10 trading days. Run `grok-4.7` (`web_search` + `x_search`) 30 minutes after the earnings call ends to score guidance quality (`-2` to `+2`) and confirm institutional analyst revisions on X.
- **Execution:** Enter after the first 15-minute opening range clears the next morning; stop at opening-range low/high.

### 18. Unusual Options Flow × Fundamental Catalyst Verification
- **Universe:** High-volume single-name equities & sector ETFs.
- **Signal:** Monitor `equities_options` handles in `prompts/watchlists.json` (`unusual_whales`, `OptionsHawk`, `SpotGamma`). Most unusual call sweeps are actually hedges against short stock — use Grok to cross-check whether a real upcoming catalyst (FDA PDUFA, M&A rumor, supply-chain leak, index inclusion) aligns with aggressive ask-side sweeps.
- **Filter:** Reject any trade where IV Rank > 85% (options already priced for perfection).

### 19. Macro Regime Dual-Momentum Filter
- **Code:** `backtests/bt_overnight_regime_filter.py`
- **Mechanism:** Combine 30-day and 90-day absolute return filters with a 50-day moving average. Step cleanly into cash/T-bills during sustained risk-off drawdowns instead of holding through -40% bear markets.
- **Grok Overlay:** Weekly `grok-4.20-multi-agent` macro committee briefing scoring liquidity regime (Fed balance sheet, credit spreads, CPI/NFP surprise trajectory) to throttle portfolio gross exposure ceiling (`60% -> 30%`) during hawkish shocks.

### 20. Cross-Asset Volatility Risk Parity
- **Universe:** SPY (Equities), TLT (Long Bonds), GLD (Gold), BTC (Digital Gold / Risk Beta).
- **Mechanism:** Weight each asset inversely proportional to its 20-day realized volatility (`w_i ∝ 1 / vol_i`), rebalanced weekly with a 10% turnover band to avoid churning fees.
- **Why It Works:** Prevents high-volatility crypto positions from hijacking 90% of total portfolio variance while letting multi-asset diversification smooth the equity curve.
