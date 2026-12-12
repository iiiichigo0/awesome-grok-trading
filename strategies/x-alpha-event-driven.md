# X-Alpha Event-Driven Strategies (6 Playbooks)

These 6 strategies exploit **Grok's single biggest moat**: native server-side `x_search` with handle whitelists, date windows, and chart image reading — capturing price repricing between the moment primary evidence hits X and when slow discretionary participants react.

---

### 1. Curated Wire Breaking-News Momentum (with Priced-In Gate)
- **Universe:** BTC, ETH, SOL, major L1s, liquid US macro proxies (SPY, QQQ, DXY, GLD).
- **Signal:** `grok-4.3` polls `allowed_x_handles` from `prompts/watchlists.json` (`macro_breaking`) every 2–5 minutes. Triggers when a primary wire breaks an unscheduled surprise (ETF approval/rejection, sovereign allocation, emergency central-bank intervention, major exchange listing) AND `priced_in_score < 0.55` (asset moved `< 1.2 * 1h ATR` since timestamp).
- **Execution:** Enter with 1.5x max leverage; trail stop at `0.8 * ATR` or exit on exponential half-life decay (3–6 hours).
- **Failure Mode:** Spoofed/hacked news accounts or "buy the rumor, sell the fact" events already priced in via prediction markets. Always require **2 independent primary handles** for high-impact trades.

### 2. Protocol Exploit / Depeg Short Circuit
- **Universe:** DeFi governance tokens, bridge tokens, yield-bearing stablecoin issuers listed on Binance/Hyperliquid perps.
- **Signal:** `x_search` monitors on-chain security researchers & whale trackers (`onchain_whales` + security handles) for verified exploit tx hashes / paused withdrawals / abnormal treasury drains.
- **Execution:** Immediate SHORT only after Grok verifies a live tx hash or official team confirmation (never unverified FUD). Strict hard stop above pre-alert high in case of whitehat rescue.
- **Failure Mode:** Shorting *after* the first -20% wick when funding goes deeply negative (-100% APR) and getting face-ripped by a whitehat return bounce.

### 3. Whale Exchange-Flow × CT Lag Divergence
- **Universe:** Top-20 crypto perps by OI.
- **Signal:** Multiple trackers (`lookonchain`, `ArkhamIntel`, `spotonchain`, `EmberCN`) report large smart-money CEX outflows/accumulation while perp price is flat and CT sentiment remains skeptical (`ct_sentiment_score < 0.0`).
- **Execution:** LONG with 24–72h swing horizon, invalidation below prior 4H structural low.
- **Failure Mode:** Internal CEX cold-wallet reshuffles mislabeled as whale accumulation — prompt Grok to explicitly verify whether destination is a labeled exchange custody address.

### 4. Token Unlock & Treasury Cliff Front-Run Filter
- **Universe:** Mid-cap altcoin perps with >$50M daily volume.
- **Signal:** `web_search` + `x_search` identifies upcoming investor/team unlock cliffs (>3% circulating supply) where VC wallets begin depositing to CEXs 48–96h early AND CT discourse is still oblivious.
- **Execution:** Relative-value SHORT vs BTC or sector index (hedges broad crypto beta!). Exit 12h after unlock timestamp (classic "unlock passed" relief rally).
- **Failure Mode:** Market makers pumping price into the unlock to create retail exit liquidity (short squeeze before the dump). Always cap leverage <= 1.5x and trade market-neutral vs BTC.

### 5. Narrative Ignition Velocity (Early Builder vs Shill Filter)
- **Universe:** Liquid sector leaders (AI Agents, Perp DEXs, RWA, DePIN, L1s).
- **Signal:** Implemented in `bots/narrative_rotation_bot.py`. Compute 48h X mention acceleration (`velocity_z > 1.5`) weighted by **account quality ratio** (core devs, quant analysts, protocol researchers vs giveaway/engagement bots).
- **Execution:** Overweight top 2 `IGNITION`/`EXPANSION` leaders; avoid or hedge `CROWDED_TOP` (`quality_ratio < 0.35`).
- **Failure Mode:** Rotating too late after a 50% vertical candle — always require price within 1.5 ATR of 20-period EMA.

### 6. CT Contrarian Capitulation / Euphoria Exhaustion
- **Universe:** BTC, ETH, SOL, HYPE.
- **Signal:** When Grok classifies CT timeline as extreme unanimity (`|ct_sentiment_score| > 0.75`) accompanied by viral "it's so over" / "supercycle forever" posts AND price fails to make a new high/low on surging volume (sweep + reclaim).
- **Execution:** Counter-trend swing with tight structural invalidation beyond the sweep wick (minimum 2.0R target).
- **Failure Mode:** Fighting genuine structural regime shifts (e.g., shorting early bull-market euphoria). Combine with derivatives funding confirmation (`crypto-perps-funding.md`).
