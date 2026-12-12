# Contributing to `grok-trading`

Contributions that raise the real-world quant & engineering bar are welcome!

## High-Value PRs
- **Exchange / Venue Adapters:** Clean paper & live execution adapters (Hyperliquid API wallet, Binance Futures, Bybit, Alpaca, Polymarket CLOB) that strictly obey `core/risk_engine.py` and `LIVE_TRADING_ARMED`.
- **New Strict `lag=1` Backtests:** Strategies in `backtests/` that run cleanly with `--synthetic` AND `--csv` and pass `tests/test_backtest_engine.py`.
- **Curated Watchlists & Prompts:** High-signal additions to `prompts/watchlists.json` or `prompts/50-grok-alpha-prompts.md` (zero shill/promotional accounts!).
- **Telemetry & Alerts:** Telegram/Discord/Slack webhook dispatchers consuming `--json` output from any bot.

## Pull Request Checklist
1. Keep core bots runnable without heavy mandatory dependencies (`--demo --dry-run` must pass out of the box).
2. Never hardcode API keys, private keys, or live trading defaults.
3. Run the full test suite before opening a PR:
   ```bash
   python -m unittest discover -s tests -v
   ```
