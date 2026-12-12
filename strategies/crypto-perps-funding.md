# Crypto Perpetual Futures & Funding Strategies (6 Playbooks)

Crypto perpetual futures offer 24/7 liquidity, transparent open interest, and real-time funding rates that directly reveal when traders are trapped offside. Pairing those hard derivatives metrics with Grok's live X crowd-temperature check turns noisy indicators into high-conviction setups.

---

### 7. Funding Rate × X Sentiment Squeeze
- **Code:** `bots/funding_sentiment_bot.py` | `backtests/bt_funding_squeeze.py`
- **Mechanism:** Negative 8h funding (`<= -0.015%`) while price grinds sideways/higher and Grok `x_search` detects skeptical/bearish CT sentiment signals trapped shorts paying carry to hold losing positions. Conversely, extreme positive funding (`>= +0.04%/8h`) + euphoric CT signals late leveraged longs vulnerable to a flush.
- **Risk Control:** Never fade positive funding alone in a strong spot-ETF-driven breakout; require a failed breakout / upper wick or decelerating OI.

### 8. Open Interest Flush Mean Reversion
- **Code:** `backtests/bt_liquidation_cascade_reversion.py`
- **Mechanism:** Forced liquidation cascades drop OI by >10–15% in <4 hours while pushing price >4.5% below VWAP on surging volume and panic X sentiment. Once forced sellers are cleared, orderbooks are thin on the upside and snap back cleanly.
- **Entry Rule:** Wait for the first 15m/1h candle that stops making lower lows + Grok confirms no fundamental hack/insolvency catalyst behind the drop.
- **Exit Rule:** Scale out 50% at 1.5R, rest at VWAP or after 24–48h time stop.

### 9. Delta-Neutral Funding Carry with Grok Regime Filter
- **Mechanism:** Long spot + short perp (1x) whenever 7-day rolling annualized funding exceeds +18% APR. Use Grok `web_search`/`x_search` daily to monitor exchange solvency, stablecoin peg health, and delisting risks.
- **Why Grok Helps:** Traditional carry bots blow up when a coin faces sudden delisting, depeg, or exchange freeze; a $0.02/day Grok regime guard catches tail risks early.

### 10. Multi-Horizon Trend + Volatility Targeting
- **Code:** `backtests/bt_crypto_trend_vol_target.py`
- **Mechanism:** Combine 14 / 35 / 60-bar trend alignment and dynamically scale notional exposure to target constant 35% annualized volatility (`weight = raw_signal * (0.35 / realized_vol_20d)`).
- **Why It Works:** Crypto exhibits extreme volatility clustering. Vol targeting automatically cuts size before blow-off tops and expands size during calm early breakouts.

### 11. Cross-Venue Perp Basis Dislocation (CEX vs Hyperliquid)
- **Mechanism:** When rapid X-driven retail waves hit one venue first (e.g., Hyperliquid perp trades 25–60 bps rich/cheap vs Binance Futures), take a converged spread trade when basis Z-score exceeds `±2.5` and funding differential confirms convergence.
- **Risk Control:** Always verify collateral transfer latency and margin buffers on both venues to avoid single-leg liquidation during extreme volatility.

### 12. Weekend Thin-Liquidity Gap Fade
- **Mechanism:** CME BTC/ETH futures close Friday 21:00 UTC and reopen Sunday 22:00 UTC. Sharp Saturday/Sunday moves driven solely by low-liquidity X rumor noise (verified via Grok `x_search` showing no primary macro/spot catalyst) frequently mean-revert back toward Friday's CME settlement price on Monday morning.
- **Invalidation:** Skip completely if a genuine weekend geopolitical or regulatory catalyst occurred.
