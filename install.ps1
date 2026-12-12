$ErrorActionPreference = "Stop"

Write-Host "============================================================"
Write-Host "  GROK TRADING — Zero-Dependency Quickstart (Windows)"
Write-Host "============================================================"

$PyCmd = if (Get-Command py -ErrorAction SilentlyContinue) { "py" } else { "python" }

if (-not (Test-Path ".env") -and (Test-Path ".env.example")) {
    Copy-Item ".env.example" ".env"
    Write-Host "[+] Created .env from .env.example (add XAI_API_KEY for live xAI API calls)"
}

Write-Host ""
Write-Host "[1/3] Running Grok 4.20 4-Agent Committee Desk (BTC --demo --dry-run)..."
& $PyCmd bots/x_alpha_desk.py --ticker BTC --demo --dry-run

Write-Host ""
Write-Host "[2/3] Running Polymarket Bayesian News-Arb Scanner (--demo --dry-run)..."
& $PyCmd bots/polymarket_edge_bot.py --limit 3 --demo --dry-run

Write-Host ""
Write-Host "[3/3] Running all 8 strict lag=1 backtests (--synthetic)..."
& $PyCmd backtests/run_all.py --synthetic

Write-Host ""
Write-Host "[DONE] Verified! Set `$env:XAI_API_KEY='xai-...' to run live Grok x_search."
