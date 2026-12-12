#!/usr/bin/env bash
set -euo pipefail

echo "============================================================"
echo "  GROK TRADING — Zero-Dependency Quickstart (macOS / Linux)"
echo "============================================================"

PYTHON_BIN="${PYTHON_BIN:-python3}"
if ! command -v "$PYTHON_BIN" >/dev/null 2>&1; then
  PYTHON_BIN="python"
fi

if [ ! -f ".env" ] && [ -f ".env.example" ]; then
  cp .env.example .env
  echo "[+] Created .env from .env.example (add XAI_API_KEY when ready for live xAI API calls)"
fi

echo ""
echo "[1/3] Running Grok 4.20 4-Agent Committee Desk (BTC --demo --dry-run)..."
"$PYTHON_BIN" bots/x_alpha_desk.py --ticker BTC --demo --dry-run

echo ""
echo "[2/3] Running Polymarket Bayesian News-Arb Scanner (--demo --dry-run)..."
"$PYTHON_BIN" bots/polymarket_edge_bot.py --limit 3 --demo --dry-run

echo ""
echo "[3/3] Running all 8 strict lag=1 backtests (--synthetic)..."
"$PYTHON_BIN" backtests/run_all.py --synthetic

echo ""
echo "[DONE] Everything verified! Export XAI_API_KEY to switch from --demo to live Grok x_search."
