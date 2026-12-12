# Grok Trading Strategy Library (24 Battle-Tested Playbooks)

Every strategy below is designed to pair **hard quantitative market structure** with **Grok's native real-time edge** (`x_search`, `web_search`, `code_execution`, and `grok-4.20-multi-agent`). No generic textbook fluff — every playbook includes signal mechanics, Grok tool filter, invalidation, and real failure modes.

## Master Catalog

| Pack | File | Count | Asset Class | Primary Grok Tool | Runnable Code |
|---|---|---|---|---|---|
| **X-Alpha Event-Driven** | [`x-alpha-event-driven.md`](x-alpha-event-driven.md) | 6 | Crypto / Macro | `x_search(allowed_x_handles=...)` | `bots/x_breaking_news_bot.py`, `backtests/bt_x_catalyst_momentum.py` |
| **Crypto Perps & Funding** | [`crypto-perps-funding.md`](crypto-perps-funding.md) | 6 | Perp Futures | `x_search` + Funding/OI API | `bots/funding_sentiment_bot.py`, `backtests/bt_funding_squeeze.py` |
| **Prediction Markets** | [`prediction-markets.md`](prediction-markets.md) | 4 | Polymarket / Kalshi | `x_search` + `web_search` + `code_execution` | `bots/polymarket_edge_bot.py`, `backtests/bt_polymarket_bayes_ev.py` |
| **Equities & Macro** | [`equities-macro.md`](equities-macro.md) | 4 | US Equities / ETFs | `x_search` + `web_search` | `bots/chart_vision_bot.py`, `backtests/bt_overnight_regime_filter.py` |
| **On-Chain & Microstructure** | [`onchain-microstructure.md`](onchain-microstructure.md) | 4 | DeFi / Spot / Perps | `x_search` + Whale Watchlists | `bots/narrative_rotation_bot.py`, `backtests/bt_liquidation_cascade_reversion.py` |

## Strategy Design Checklist (Mandatory Before Paper Trading)
1. **Economic rationale:** Who is on the other side of this trade, and why are they forced or biased to lose?
2. **Half-life:** Does the alpha decay in 15 minutes (breaking news), 48 hours (funding squeeze), or 30 days (macro trend)?
3. **Cost budget:** Does expected edge comfortably exceed taker fees + spread + funding + slippage?
4. **Hard kill-switch:** What exact price or X-headline invalidates the thesis immediately?
