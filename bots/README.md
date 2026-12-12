# Grok Trading Bot Arsenal

Six self-contained, production-structured trading bots engineered specifically around **Grok's native advantages**: server-side `x_search` (live X firehose with handle & date filtering + image understanding), `web_search`, `code_execution`, and `grok-4.20-multi-agent` / `grok-4.7` reasoning.

Every bot runs in **zero-dependency `--demo --dry-run` mode** out of the box, and switches seamlessly to live xAI API + live public market data when `XAI_API_KEY` is set.

## Bot Matrix

| # | Bot | File | Default Model | Grok Tools Used | Edge | Run Command |
|---|---|---|---|---|---|---|
| 1 | **4-Agent Committee Desk** | `x_alpha_desk.py` | `grok-4.20-multi-agent` | `x_search`, `web_search`, `code_execution` | Harper/Benjamin/Lucas/Captain internal debate + 19 hard risk rules | `python bots/x_alpha_desk.py --ticker BTC --demo --dry-run` |
| 2 | **Breaking News & Whale Sniper** | `x_breaking_news_bot.py` | `grok-4.3` | `x_search(allowed_x_handles=...)` | Curated wire/whale watchlists, rumor filter, priced-in gate | `python bots/x_breaking_news_bot.py --ticker ETH --watchlist onchain_whales --demo --dry-run` |
| 3 | **Funding × X Sentiment Squeeze** | `funding_sentiment_bot.py` | `grok-4.3` | `x_search` + Binance/Hyperliquid live funding | Contrarian short-squeeze & long-flush detection | `python bots/funding_sentiment_bot.py --ticker SOL --demo --dry-run` |
| 4 | **Polymarket News-Arb Scanner** | `polymarket_edge_bot.py` | `grok-4.7` | `x_search`, `web_search`, `code_execution` + Gamma API | Bayesian posterior vs market odds + quarter-Kelly sizing | `python bots/polymarket_edge_bot.py --limit 3 --demo --dry-run` |
| 5 | **CT Narrative Velocity Rotator** | `narrative_rotation_bot.py` | `grok-4.3` | `x_search` (48h cross-sector) | Separates early builder ignition from bot-spam blow-off tops | `python bots/narrative_rotation_bot.py --demo --dry-run` |
| 6 | **Chart Vision & Sweep Scanner** | `chart_vision_bot.py` | `grok-4.7` | `x_search(enable_image_understanding=True)` | Reads X orderflow charts to avoid crowded breakout traps | `python bots/chart_vision_bot.py --ticker BTC --demo --dry-run` |

## Cost Control Tips (Running 24/7 for < $3/day)

1. Use **`grok-4.3`** ($1.25/M input, $0.20/M cached) for frequent scans (Bots 2, 3, 5).
2. Escalate to **`grok-4.20-multi-agent`** or **`grok-4.7`** only when a scanner triggers a candidate trade.
3. Always scope `x_search` with `allowed_x_handles` (from `prompts/watchlists.json`) and tight `from_date` windows to keep fetched post count low (~$5 per 1,000 fetched posts).
4. Add `--json` to any bot to pipe verdicts into Telegram, Discord, webhook alerts, or your execution adapter.
