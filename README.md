<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/banner-dark.png">
    <source media="(prefers-color-scheme: light)" srcset="assets/banner-light.png">
    <img alt="Grok Trading — Open-Source Autonomous Quant Arsenal" src="assets/banner-dark.png" width="100%">
  </picture>
</p>

<h1 align="center">Grok Trading</h1>

<p align="center">
  <strong>Autonomous trading bots, real-time X firehose alpha engines, and a 4-agent quant desk powered by Grok 4.7 &amp; Grok 4.20 Multi-Agent.</strong><br>
  Zero X scrapers. Zero $5k/mo Twitter API fees. 19 hard deterministic Python risk rules the LLM can never override.
</p>

<p align="center">
  <a href="https://github.com/iiiichigo0/awesome-grok-trading/stargazers"><img src="https://img.shields.io/github/stars/iiiichigo0/awesome-grok-trading?style=flat-square&color=09090B&labelColor=F97316&label=Stars" alt="GitHub Stars"></a>
  <img src="https://img.shields.io/badge/Grok-4.7_%2B_4.20_Multi--Agent-09090B?style=flat-square&labelColor=27272A" alt="Grok 4.7 + 4.20 Multi-Agent">
  <img src="https://img.shields.io/badge/Trading_Bots-6_Runnable-09090B?style=flat-square&labelColor=27272A" alt="6 Trading Bots">
  <img src="https://img.shields.io/badge/Strategies-24_Playbooks-09090B?style=flat-square&labelColor=27272A" alt="24 Strategies">
  <img src="https://img.shields.io/badge/Backtests-8_Strict_Lag--1-09090B?style=flat-square&labelColor=27272A" alt="8 Backtests">
  <img src="https://img.shields.io/badge/Risk_Gate-19_Hard_Rules-EA580C?style=flat-square&labelColor=09090B" alt="19 Risk Rules">
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-09090B?style=flat-square&labelColor=27272A" alt="MIT License"></a>
</p>

<p align="center">
  <a href="#-run-in-30-seconds">⚡ Quickstart</a> ·
  <a href="#-the-6-grok-trading-bots">🤖 6 Bots</a> ·
  <a href="#-architecture">🧠 4-Agent Desk</a> ·
  <a href="#-8-runnable-backtests">🧪 Backtests</a> ·
  <a href="#-24-strategy-playbooks">📈 Strategies</a> ·
  <a href="#-prompt-vault--one-prompt-hedge-fund">🔥 Prompts</a> ·
  <a href="guides/grok-api-trading-setup.md">💸 &lt;$3/day Setup</a>
</p>

> ⭐ **If this repo saves you weeks of building or catches one bad trade, drop a Star so other traders and quants can find it.**

---

## ⚡ Why Grok Beats Every Other Model at Live Trading

Other AI trading repos bolt LLMs onto static price charts and blind news scrapers. **Grok is the only frontier model with native server-side access to the real-time X firehose** — where crypto catalysts, whale wallet alerts, macro wires, earnings reactions, and Polymarket repricings actually break first.

| Edge | Claude / ChatGPT Trading Bots | **Grok Trading (`grok-4.7` + `grok-4.20-multi-agent`)** |
|---|---|---|
| **Live X / CT Firehose** | ❌ No native X access (fragile scrapers or $5k/mo API) | ✅ **Native server-side `x_search`** (handle whitelists, date windows, threads & chart vision) |
| **Multi-Agent Debate** | ⚠️ Bolted-on external multi-agent wrappers | ✅ **Native 4-agent internal committee** (Harper · Benjamin · Lucas · Captain) |
| **Server-Side Quant Math** | ⚠️ External sandbox required | ✅ **Native `code_execution` + `web_search`** inside a single `/v1/responses` call |
| **24/7 Scanning Economics** | High token burn | ✅ **Two-tier cascade:** `grok-4.3` ($1.25/M, **$0.20/M cached**) → `grok-4.7` ($2/$6/M) |
| **Execution Safety** | Often prompt-only "be careful" | ✅ **19 deterministic Python risk rules** + quarter-Kelly cap + drawdown kill-switch |
| **Zero-Friction Setup** | Heavy dependency conflicts | ✅ **Zero-dependency Python core** (works live with `XAI_API_KEY` or offline in `--demo`) |

---

## 🚀 Run in 30 Seconds

**Works out of the box with pure Python 3.10+ (zero `pip install` needed for core bots & backtests).**

### macOS / Linux
```bash
git clone https://github.com/iiiichigo0/awesome-grok-trading.git
cd awesome-grok-trading
./install.sh
```

### Windows (PowerShell)
```powershell
git clone https://github.com/iiiichigo0/awesome-grok-trading.git
cd awesome-grok-trading
.\install.ps1
```

### Or run directly right now (no API key needed for `--demo`!)
```bash
# 1. Run the Grok 4.20 4-Agent Committee Desk on BTC
python bots/x_alpha_desk.py --ticker BTC --demo --dry-run

# 2. Scan live Polymarket Bayesian EV edges
python bots/polymarket_edge_bot.py --limit 3 --demo --dry-run

# 3. Run all 8 strict lag=1 backtests & print Gross vs Net leaderboard
python backtests/run_all.py --synthetic
```

### Go live with your xAI API key (paper / dry-run)
```bash
cp .env.example .env
# Add XAI_API_KEY=xai-... (get yours at console.x.ai)
export XAI_API_KEY="xai-..."

# Hits real https://api.x.ai/v1/responses + live Binance/Hyperliquid/Polymarket feeds!
python bots/x_alpha_desk.py --ticker SOL --paper
```

---

## 🧠 Architecture

<p align="center">
  <img src="assets/architecture-card.jpg" alt="Grok Multi-Agent Trading Desk Pipeline" width="100%">
</p>

1. **Live Signal Inputs (`core/market_data.py` + `prompts/watchlists.json`):** Pulls live public perpetual funding rates, Open Interest, bid-ask spreads, Polymarket Gamma odds, and curated high-signal X watchlists (`<=10` handles per call).
2. **Grok 4.20 4-Agent Committee (`bots/x_alpha_desk.py`):**
   - **Harper** *(Live X & Web Researcher)* — scans `x_search` + `web_search`, filters shills/spoofs, verifies primary catalysts.
   - **Benjamin** *(Quant & Code Execution)* — checks ATR, funding crowding, reward-to-risk, and fractional-Kelly EV.
   - **Lucas** *(Contrarian Bear Critic)* — ruthlessly attacks the thesis, hunting for crowded traps and invalidation triggers.
   - **Captain** *(Portfolio Manager)* — synthesizes the debate into ONE strict JSON trade proposal (or `FLAT`).
3. **19 Hard Deterministic Risk Rules (`core/risk_engine.py`):** Pure Python prop-desk guardrail. **Grok cannot override it.** Checks daily loss kill-switch (-3%), max drawdown (-12%), single-position cap (10%), gross/sector caps (60%/30%), leverage cap (3x), risk-at-stop (1.5%), quarter-Kelly ceiling, liquidity/spread/funding caps, and `LIVE_TRADING_ARMED`.
4. **Execution Verdict (`core/portfolio.py`):** Emits auditable **`GO`**, **`GO_SMALLER`**, or **`NO_GO`** with exact approved notional, rule breakdown, and X citations. Logs to local paper ledger by default.

---

## 🤖 The 6 Grok Trading Bots

Every bot lives in [`bots/`](bots/README.md) and supports `--demo`, `--dry-run`, and `--json` (for piping into Telegram, Discord, or custom execution adapters).

| # | Bot | Model | Native Grok Edge | Quick Command |
|---|---|---|---|---|
| **1** | **4-Agent Committee Desk** | `grok-4.20-multi-agent` | `x_search` + `web_search` + `code_execution` internal 4-agent debate | `python bots/x_alpha_desk.py --ticker BTC --demo --dry-run` |
| **2** | **Breaking News & Whale Sniper** | `grok-4.3` | Handle-scoped `x_search` (`watchlists.json`) + rumor & priced-in gate | `python bots/x_breaking_news_bot.py --ticker ETH --watchlist onchain_whales --demo --dry-run` |
| **3** | **Funding × X Sentiment Squeeze** | `grok-4.3` | Live Binance/Hyperliquid 8h funding × Grok CT euphoria/capitulation score | `python bots/funding_sentiment_bot.py --ticker SOL --demo --dry-run` |
| **4** | **Polymarket News-Arb Scanner** | `grok-4.7` | Live Gamma odds vs Grok Bayesian posterior + 0.25x Kelly sizing | `python bots/polymarket_edge_bot.py --limit 3 --demo --dry-run` |
| **5** | **CT Narrative Velocity Rotator** | `grok-4.3` | 48h sector mention acceleration weighted by builder-vs-shill quality ratio | `python bots/narrative_rotation_bot.py --demo --dry-run` |
| **6** | **Chart Vision & Sweep Scanner** | `grok-4.7` | Multimodal `x_search(enable_image_understanding=True)` liquidity-trap filter | `python bots/chart_vision_bot.py --ticker BTC --demo --dry-run` |

---

## 🧪 8 Runnable Backtests (Strict `lag=1`, Zero Lookahead)

Most AI trading repos fake equity curves by leaking bar `t` into bar `t`, dropping fees, or backtesting LLMs on historical dates where training weights already know the future (read [`guides/anti-slop-backtesting.md`](guides/anti-slop-backtesting.md)).

[`backtests/engine.py`](backtests/engine.py) hard-enforces:
- **Strict `lag=1` execution** (`weights[t-1] * return[t]`)
- **Fees (6 bps) + Slippage (4 bps) + Perpetual Funding** deducted every bar
- **Gross vs Net** AND **In-Sample (65%) vs Out-of-Sample (35%)** side-by-side

```bash
# Run all 8 strategies at once
python backtests/run_all.py --synthetic

# Or test any strategy on your own real historical exchange OHLCV CSV
python backtests/bt_funding_squeeze.py --csv data/btcusdt_daily.csv
```

Includes: `bt_funding_squeeze.py` · `bt_x_catalyst_momentum.py` · `bt_crypto_trend_vol_target.py` · `bt_liquidation_cascade_reversion.py` · `bt_narrative_rotation.py` · `bt_pairs_stat_arb.py` · `bt_polymarket_bayes_ev.py` · `bt_overnight_regime_filter.py`

---

## 📈 24 Strategy Playbooks

Deep, execution-focused specs inside [`strategies/`](strategies/README.md) — every strategy lists signal mechanics, exact Grok tool filters, invalidation, and failure modes:

| Pack | Count | Highlights |
|---|---|---|
| [`strategies/x-alpha-event-driven.md`](strategies/x-alpha-event-driven.md) | 6 | Breaking-Wire Priced-In Gate, Exploit Short Circuit, Whale Flow × CT Lag, Unlock Cliff Front-Run, Narrative Ignition, CT Exhaustion |
| [`strategies/crypto-perps-funding.md`](strategies/crypto-perps-funding.md) | 6 | Funding × Sentiment Squeeze, OI Flush Reversion, Delta-Neutral Carry + Regime Guard, Vol-Targeted Trend, CEX/Hyperliquid Basis Arb, Weekend CME Gap |
| [`strategies/prediction-markets.md`](strategies/prediction-markets.md) | 4 | Polymarket Bayesian News Arb, Resolution Fine-Print Edge, Multi-Outcome Basket Arb, Late-Stage Bond Sentinel |
| [`strategies/equities-macro.md`](strategies/equities-macro.md) | 4 | Post-Earnings Tone Drift (PEAD), Unusual Options Disambiguator, Macro Dual-Momentum Regime, Cross-Asset Risk Parity |
| [`strategies/onchain-microstructure.md`](strategies/onchain-microstructure.md) | 4 | Smart-Money Copy + Spoof Filter, Stablecoin Supply Impulse, Pairs Stat-Arb + Catalyst Veto, Chart-Vision Liquidity Sweep |

---

## 🔥 Prompt Vault & One-Prompt AI Hedge Fund

| Resource | What's Inside |
|---|---|
| [`prompts/one-prompt-hedge-fund.txt`](prompts/one-prompt-hedge-fund.txt) | **Single master prompt** to instruct Grok 4.7 (or any coding agent) to spin up, backtest, verify, and operate a 4-agent paper-trading desk with hard risk rules |
| [`prompts/50-grok-alpha-prompts.md`](prompts/50-grok-alpha-prompts.md) | **50 battle-tested copy-paste prompts** across 7 workflows (X Alpha Mining, Whale Forensics, Perp Squeezes, Polymarket Bayes, Equities/Macro, Backtest Roasting, Risk Audits) |
| [`prompts/watchlists.json`](prompts/watchlists.json) | Curated high-signal X handle watchlists (`macro_breaking`, `onchain_whales`, `crypto_derivatives`, `prediction_markets`, `equities_options`) wired directly into `x_search` |
| [`GROK.md`](GROK.md) | Drop-in agent system instructions enforcing strict quant rigor and paper-first safety |

---

## 🛡️ Guides & Hardening

- **[Grok API Trading Setup (`<$3/day` 24/7 Cascade)](guides/grok-api-trading-setup.md)** — Exact 2026 xAI model routing (`grok-4.3` → `grok-4.20-multi-agent` / `grok-4.7`), `xai-sdk` vs `/v1/responses`, prompt caching, and `x_search` cost optimization.
- **[Live Execution Safety & All 19 Risk Rules](guides/live-execution-safety.md)** — Hyperliquid API wallet setup (no withdraw perms), Binance IP lock-down, Alpaca graduation criteria, and kill-switch configuration.
- **[Anti-Slop Backtesting: 12 Ways AI Bots Lie](guides/anti-slop-backtesting.md)** — Including **X-Search Hindsight Contamination**, prompt-injection defenses against malicious X posts, and alpha-decay exits.

---

## 🗂️ Repository Map

```text
grok-trading/
├── assets/         # Dark/light hero banners + multi-agent architecture card
├── core/           # Zero-dep xAI /v1/responses client, 19-rule RiskEngine, market feeds, paper ledger
├── bots/           # 6 runnable Grok trading bots (--demo / --dry-run / --paper / --json)
├── backtests/      # Strict lag=1 engine + 8 runnable strategies + leaderboard CLI
├── strategies/     # 24 quantitative & X-native trading playbooks
├── prompts/        # One-prompt hedge fund, 50 alpha prompts, curated X watchlists
├── guides/         # <$3/day xAI API setup, live hardening, 12 anti-slop backtesting rules
├── tests/          # Automated unit test suite (risk rules, no-lookahead proof, end-to-end bot smoke tests)
└── GROK.md         # Agent constitution for autonomous research & desk operation
```

---

## 🧪 Run the Test Suite

```bash
python -m unittest discover -s tests -v
```

---

## 🙌 Contribute & Support

PRs are welcome for new exchange adapters (Hyperliquid, Binance, Bybit, Alpaca, Polymarket CLOB), new strict `lag=1` backtests, and curated X watchlists — see [`CONTRIBUTING.md`](CONTRIBUTING.md).

> ⭐ **Star `iiiichigo0/awesome-grok-trading`** to bookmark new Grok bots, strategies, and xAI API upgrades as they drop.

---

## ⚖️ License & Disclaimer

Released under the [MIT License](LICENSE). **Not financial advice.** Read [`DISCLAIMER.md`](DISCLAIMER.md) before trading real capital. Independent open-source project — not affiliated with or endorsed by xAI or X Corp.
