# Grok Trading Prompt Vault

High-signal prompts engineered specifically for **Grok 4.7**, **Grok 4.20 Multi-Agent**, and **Grok 4.3** — exploiting native `x_search`, `web_search`, `code_execution`, and multi-agent debate.

## Files
- [`one-prompt-hedge-fund.txt`](one-prompt-hedge-fund.txt) — Single master prompt to instruct Grok 4.7 (or any coding agent) to architect, backtest, and run an autonomous 4-agent paper-trading desk with hard Python risk limits.
- [`50-grok-alpha-prompts.md`](50-grok-alpha-prompts.md) — 50 battle-tested trading prompts across 7 workflows (X Alpha Mining, Whale/On-Chain Forensics, Derivatives & Squeeze Detection, Polymarket Bayesian EV, Strategy Design, Backtest Roasting, and Risk/Journal Auditing).
- [`watchlists.json`](watchlists.json) — Structured high-signal X handle lists fed directly into `x_search(allowed_x_handles=...)`.

## Golden Rules for Prompting Grok in Trading
1. **Always bound your `x_search` window and source quality** — specify lookback hours and tell Grok to reject giveaway bots, engagement bait, and unverified screenshots.
2. **Force an explicit Contrarian Bear / Lucas pass** — never ask "should I buy X?"; always force Grok to build the strongest case for why the trade loses money first.
3. **Demand structured JSON with invalidation prices** — prose hides sloppy risk-reward; JSON forces exact entry, stop-loss, take-profit, and estimated probability.
4. **Never let the prompt make sizing decisions unchecked** — route every JSON output through `core/risk_engine.py`.
