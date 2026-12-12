# On-Chain & Microstructure Strategies (4 Playbooks)

Combining verifiable blockchain state (wallet flows, DEX/CEX liquidity skew, stablecoin mints) with Grok's real-time X context eliminates the #1 weakness of blind on-chain bots: misinterpreting routine treasury/custodian transfers as directional alpha.

---

### 21. Smart-Money Copy Trade with Decay & Spoof Filter
- **Mechanism:** Track proven high-Sharpe on-chain wallets via `onchain_whales` feeds. Before copying an entry, invoke Grok `x_search` to check whether (a) the wallet is publicly known to farm copy-traders as exit liquidity, and (b) price has already moved >3% since the block timestamp.
- **Rule:** Never copy entries older than 15 minutes on thin-liquidity DEX pairs; focus strictly on liquid >$10M daily volume assets.

### 22. Stablecoin Supply Impulse Regime
- **Mechanism:** Sustained 30-day net expansion in USDT + USDC supply on Ethereum/Solana/Arbitrum correlates strongly with spot buying power entering crypto. Use Grok `web_search` + on-chain dashboards weekly to flag regime inflection from contracting -> expanding stablecoin float, raising base trend allocation accordingly.

### 23. Cointegrated Crypto Pairs Stat-Arb (Z-Score + Catalyst Veto)
- **Code:** `backtests/bt_pairs_stat_arb.py`
- **Mechanism:** Trade rolling 30-day log-ratio mean reversion between correlated ecosystem leaders (e.g., ETH/BTC, SOL/AVAX, ARB/OP) when `|Z| > 1.8`, exiting at `|Z| < 0.35`.
- **Grok's Killer Add-On (Catalyst Veto):** Pure statistical pairs bots get destroyed when one leg has a real structural break (hack, SEC lawsuit, major tokenomics overhaul). Before entering any `|Z| > 1.8` fade, call `grok-4.3` + `x_search`: *"Is there a verified fundamental shock explaining this divergence?"* If YES → **VETO the mean-reversion trade**!

### 24. Liquidity Sweep + Chart Vision Validation
- **Code:** `bots/chart_vision_bot.py`
- **Mechanism:** Retail traders pile stops right below obvious horizontal supports and above equal highs. Using Grok's multimodal `x_search(enable_image_understanding=True)`, scan consensus chart levels posted across X, wait for price to **sweep** the obvious stop cluster and reclaim the range on strong delta, then enter with stop tucked beyond the sweep wick.
- **Why It Works:** Turns crowded retail TA charts on X into a live liquidity-map indicator rather than noise.
