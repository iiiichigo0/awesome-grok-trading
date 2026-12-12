# Prediction Market (Polymarket / Kalshi) Strategies (4 Playbooks)

Prediction markets are arguably the **highest signal-to-noise arena for LLM trading bots** because payoffs are clean binary probabilities (`$0` or `$1`), there are zero overnight funding fees, and prices frequently lag breaking primary evidence on X by 2 to 45 minutes.

---

### 13. Breaking-News Bayesian Probability Arbitrage
- **Code:** `bots/polymarket_edge_bot.py` | `backtests/bt_polymarket_bayes_ev.py`
- **Mechanism:** Poll liquid Polymarket contracts (`liquidity > $200k`) via Gamma API. Whenever fresh posts appear on `x_search` or `web_search`, ask `grok-4.7` (with `code_execution` enabled) to compute an explicit Bayesian update from base rate + new evidence.
- **Trade Rule:** Only bet when `|p_grok - p_market| >= 0.06` after accounting for CLOB bid-ask spread (~1–2¢). Size strictly at **0.25x Kelly** capped at 6% bankroll per contract.

### 14. Resolution-Rule Fine-Print Edge
- **Mechanism:** Retail bettors read only the market title ("Will X happen by Friday?"), not the exact resolution source, timezone cutoff, or UMA oracle clarification rules.
- **Grok Edge:** Feed the full market description + recent X clarifications from the official resolution source into `grok-4.7` (`reasoning_effort="high"`). Frequently uncovers 10–25¢ mispricings when a technical condition has already been satisfied or ruled impossible.
- **Failure Mode:** Disputed UMA oracle outcomes — never bet >3% bankroll on ambiguous wording markets.

### 15. Correlated Multi-Outcome Basket Arbitrage
- **Mechanism:** Across related markets (e.g., "Fed cuts 25bps", "Fed cuts 50bps", "Fed holds", or mutually exclusive election/crypto-price brackets), implied probabilities periodically sum to `< 0.96` or `> 1.05` during volatile breaking news on X.
- **Execution:** Use Grok `code_execution` to verify logical exhaustiveness/mutual exclusivity of resolution definitions before buying the full underpriced basket or selling the overpriced synthetic leg.

### 16. Late-Stage Near-Certainty Yield ("Bonding" with Tail-Risk Guard)
- **Mechanism:** Buying 94–97¢ shares on events whose outcome is effectively settled days before formal resolution yields high annualized returns — *if* you avoid the 1-in-30 black swan reversal.
- **Grok Edge:** Run an hourly `grok-4.3` + `x_search` sentinel specifically hunting for legal challenges, recounts, or unexpected reversals; auto-exit at market if any credible counter-evidence surfaces.
