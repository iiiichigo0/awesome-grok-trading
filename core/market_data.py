"""Zero-dependency Market Data Connectors + Deterministic Synthetic Data Generator.

Fetches live public market state from:
- Binance Futures public API (spot/perp price, 24h volume, funding rate, open interest)
- Hyperliquid public info API (perp mark price, funding, OI)
- Polymarket Gamma public API (active prediction market contracts & odds)

Automatically falls back to realistic deterministic synthetic snapshots in `--demo` / offline mode.
"""

from __future__ import annotations

import json
import math
import random
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any

from core.models import MarketSnapshot


DEMO_SNAPSHOTS: dict[str, dict[str, Any]] = {
    "BTC": {
        "venue": "binance-perp (demo)",
        "price": 104_250.0,
        "change_24h_pct": 2.85,
        "volume_24h_usd": 28_400_000_000.0,
        "spread_bps": 0.6,
        "funding_rate_8h": -0.00018,  # Negative funding while price grinds up -> squeeze fuel
        "open_interest_usd": 9_150_000_000.0,
        "atr_14_pct": 0.031,
    },
    "ETH": {
        "venue": "binance-perp (demo)",
        "price": 3_840.0,
        "change_24h_pct": 1.42,
        "volume_24h_usd": 14_200_000_000.0,
        "spread_bps": 1.1,
        "funding_rate_8h": 0.00012,
        "open_interest_usd": 4_620_000_000.0,
        "atr_14_pct": 0.039,
    },
    "SOL": {
        "venue": "hyperliquid-perp (demo)",
        "price": 238.50,
        "change_24h_pct": 5.60,
        "volume_24h_usd": 6_850_000_000.0,
        "spread_bps": 2.2,
        "funding_rate_8h": 0.00048,  # Crowded longs
        "open_interest_usd": 1_890_000_000.0,
        "atr_14_pct": 0.056,
    },
    "HYPE": {
        "venue": "hyperliquid-perp (demo)",
        "price": 34.80,
        "change_24h_pct": 8.20,
        "volume_24h_usd": 920_000_000.0,
        "spread_bps": 4.5,
        "funding_rate_8h": -0.00025,
        "open_interest_usd": 410_000_000.0,
        "atr_14_pct": 0.072,
    },
    "NVDA": {
        "venue": "alpaca-equities (demo)",
        "price": 152.40,
        "change_24h_pct": 1.95,
        "volume_24h_usd": 31_000_000_000.0,
        "spread_bps": 1.2,
        "funding_rate_8h": 0.0,
        "open_interest_usd": 0.0,
        "atr_14_pct": 0.029,
    },
    "TSLA": {
        "venue": "alpaca-equities (demo)",
        "price": 388.20,
        "change_24h_pct": -1.35,
        "volume_24h_usd": 24_500_000_000.0,
        "spread_bps": 1.5,
        "funding_rate_8h": 0.0,
        "open_interest_usd": 0.0,
        "atr_14_pct": 0.044,
    },
}


def _http_get_json(url: str, timeout: int = 8) -> Any:
    req = urllib.request.Request(url, headers={"User-Agent": "grok-trading/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _http_post_json(url: str, payload: dict[str, Any], timeout: int = 8) -> Any:
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "User-Agent": "grok-trading/1.0",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_perp_snapshot(symbol: str, demo: bool = False) -> MarketSnapshot:
    """Fetch live Binance Futures / Hyperliquid snapshot, or deterministic demo snapshot."""
    clean = symbol.upper().replace("USDT", "").replace("-PERP", "")
    if demo:
        base = DEMO_SNAPSHOTS.get(clean, DEMO_SNAPSHOTS["BTC"])
        return MarketSnapshot(
            symbol=clean,
            venue=base["venue"],
            price=base["price"],
            change_24h_pct=base["change_24h_pct"],
            volume_24h_usd=base["volume_24h_usd"],
            spread_bps=base["spread_bps"],
            funding_rate_8h=base["funding_rate_8h"],
            open_interest_usd=base["open_interest_usd"],
            atr_14_pct=base["atr_14_pct"],
            bid=base["price"] * (1 - base["spread_bps"] / 20_000),
            ask=base["price"] * (1 + base["spread_bps"] / 20_000),
        )

    # Try Binance Futures public REST first
    pair = f"{clean}USDT"
    try:
        ticker = _http_get_json(f"https://fapi.binance.com/fapi/v1/ticker/24hr?symbol={pair}")
        premium = _http_get_json(f"https://fapi.binance.com/fapi/v1/premiumIndex?symbol={pair}")
        book = _http_get_json(f"https://fapi.binance.com/fapi/v1/ticker/bookTicker?symbol={pair}")
        oi = _http_get_json(f"https://fapi.binance.com/fapi/v1/openInterest?symbol={pair}")

        price = float(ticker["lastPrice"])
        bid = float(book["bidPrice"])
        ask = float(book["askPrice"])
        spread_bps = ((ask - bid) / max(price, 1e-9)) * 10_000
        high = float(ticker["highPrice"])
        low = float(ticker["lowPrice"])
        approx_atr = max(0.008, (high - low) / max(price, 1e-9))

        return MarketSnapshot(
            symbol=clean,
            venue="binance-futures-live",
            price=price,
            change_24h_pct=float(ticker["priceChangePercent"]),
            volume_24h_usd=float(ticker["quoteVolume"]),
            spread_bps=round(spread_bps, 2),
            funding_rate_8h=float(premium["lastFundingRate"]),
            open_interest_usd=float(oi["openInterest"]) * price,
            atr_14_pct=round(approx_atr, 4),
            bid=bid,
            ask=ask,
        )
    except Exception:
        pass

    # Fallback: Hyperliquid public info API
    try:
        hl_data = _http_post_json(
            "https://api.hyperliquid.xyz/info", {"type": "metaAndAssetCtxs"}
        )
        universe = hl_data[0]["universe"]
        ctxs = hl_data[1]
        for meta, ctx in zip(universe, ctxs):
            if meta["name"].upper() == clean:
                price = float(ctx["markPx"])
                prev = float(ctx["prevDayPx"]) or price
                funding_1h = float(ctx["funding"])
                return MarketSnapshot(
                    symbol=clean,
                    venue="hyperliquid-live",
                    price=price,
                    change_24h_pct=((price - prev) / prev) * 100.0,
                    volume_24h_usd=float(ctx["dayNtlVlm"]),
                    spread_bps=3.0,
                    funding_rate_8h=funding_1h * 8.0,
                    open_interest_usd=float(ctx["openInterest"]) * price,
                    atr_14_pct=0.04,
                    bid=price * 0.99985,
                    ask=price * 1.00015,
                )
    except Exception:
        pass

    # Final graceful fallback to demo snapshot with clear tag
    snap = fetch_perp_snapshot(clean, demo=True)
    snap.venue = f"{snap.venue} [offline-fallback]"
    return snap


@dataclass
class PolymarketContract:
    """Simplified binary prediction-market contract."""

    market_id: str
    question: str
    yes_price: float  # implied probability 0.0 - 1.0
    no_price: float
    volume_24h_usd: float
    liquidity_usd: float
    end_date: str
    slug: str = ""


DEMO_POLYMARKETS: list[PolymarketContract] = [
    PolymarketContract(
        market_id="demo-pm-001",
        question="Will the Federal Reserve cut interest rates by >=25 bps at the next FOMC meeting?",
        yes_price=0.61,
        no_price=0.39,
        volume_24h_usd=4_850_000.0,
        liquidity_usd=2_100_000.0,
        end_date="2027-01-29",
        slug="fed-rate-cut-next-fomc",
    ),
    PolymarketContract(
        market_id="demo-pm-002",
        question="Will Spot SOL ETF record >$500M net weekly inflows this month?",
        yes_price=0.44,
        no_price=0.56,
        volume_24h_usd=1_920_000.0,
        liquidity_usd=840_000.0,
        end_date="2026-12-31",
        slug="spot-sol-etf-inflows",
    ),
    PolymarketContract(
        market_id="demo-pm-003",
        question="Will BTC close above $115,000 before quarter end?",
        yes_price=0.37,
        no_price=0.63,
        volume_24h_usd=6_400_000.0,
        liquidity_usd=3_250_000.0,
        end_date="2026-12-31",
        slug="btc-above-115k-q4",
    ),
]


def fetch_polymarkets(limit: int = 5, demo: bool = False) -> list[PolymarketContract]:
    """Fetch top active liquid contracts from Polymarket Gamma public API."""
    if demo:
        return DEMO_POLYMARKETS[:limit]
    try:
        url = (
            "https://gamma-api.polymarket.com/markets"
            f"?active=true&closed=false&order=volume24hr&ascending=false&limit={limit}"
        )
        raw = _http_get_json(url)
        contracts: list[PolymarketContract] = []
        for item in raw:
            prices = item.get("outcomePrices")
            if isinstance(prices, str):
                prices = json.loads(prices)
            if not prices or len(prices) < 2:
                continue
            contracts.append(
                PolymarketContract(
                    market_id=str(item.get("id", "")),
                    question=str(item.get("question", "")),
                    yes_price=float(prices[0]),
                    no_price=float(prices[1]),
                    volume_24h_usd=float(item.get("volume24hr", 0) or 0),
                    liquidity_usd=float(item.get("liquidityNum", 0) or 0),
                    end_date=str(item.get("endDate", ""))[:10],
                    slug=str(item.get("slug", "")),
                )
            )
        return contracts or DEMO_POLYMARKETS[:limit]
    except Exception:
        return DEMO_POLYMARKETS[:limit]


@dataclass
class OHLCVBar:
    """Single OHLCV + synthetic funding/sentiment bar for pure-Python backtesting."""

    idx: int
    open: float
    high: float
    low: float
    close: float
    volume: float
    funding_8h: float = 0.0
    x_sentiment: float = 0.0  # -1.0 (panic) to +1.0 (euphoria)
    x_velocity: float = 1.0   # mention velocity z-score


def generate_synthetic_series(
    n_bars: int = 750,
    seed: int = 42,
    start_price: float = 100.0,
    drift_per_bar: float = 0.0004,
    vol_per_bar: float = 0.022,
    regime_switches: bool = True,
) -> list[OHLCVBar]:
    """Generate realistic crypto-like daily/4h OHLCV + funding + X-sentiment series.

    Includes volatility clustering, trending vs mean-reverting regimes, funding crowding,
    and occasional liquidation cascades so backtests face realistic stress conditions.
    """
    rng = random.Random(seed)
    bars: list[OHLCVBar] = []
    price = start_price
    vol = vol_per_bar
    regime = 1.0  # +1 bull trend, -1 bear/chop
    sentiment = 0.0

    for i in range(n_bars):
        if regime_switches and i > 0 and i % 120 == 0:
            regime = rng.choice([1.0, 0.4, -0.7])

        # GARCH-like volatility persistence + rare shock
        shock = rng.gauss(0.0, 1.0)
        is_cascade = rng.random() < 0.025
        cascade_move = -abs(rng.gauss(0.06, 0.025)) if is_cascade else 0.0

        vol = max(0.008, min(0.09, 0.88 * vol + 0.12 * abs(shock) * vol_per_bar))
        ret = (drift_per_bar * regime) + vol * shock + cascade_move

        # Mean-revert next bar slightly after extreme liquidation cascades
        if bars and bars[-1].close < bars[-1].open * 0.945:
            ret += 0.018

        open_p = price
        close_p = max(1.0, open_p * math.exp(ret))
        wick_up = abs(rng.gauss(0.0, vol * 0.6))
        wick_dn = abs(rng.gauss(0.0, vol * 0.6))
        high_p = max(open_p, close_p) * (1.0 + wick_up)
        low_p = min(open_p, close_p) * max(0.5, 1.0 - wick_dn)
        volume = 1_000_000.0 * (1.0 + 2.5 * abs(ret) / max(vol, 0.01)) * rng.uniform(0.7, 1.4)

        # Sentiment lags price slightly and overshoots at extremes (creating contrarian edges!)
        sentiment = max(-1.0, min(1.0, 0.72 * sentiment + 5.5 * ret + rng.gauss(0, 0.14)))
        # Funding mirrors crowded sentiment
        funding = max(-0.0015, min(0.0020, 0.00045 * sentiment + rng.gauss(0, 0.00012)))
        velocity = max(0.2, 1.0 + 3.0 * abs(ret) / max(vol_per_bar, 0.01) + rng.gauss(0, 0.4))

        bars.append(
            OHLCVBar(
                idx=i,
                open=round(open_p, 4),
                high=round(high_p, 4),
                low=round(low_p, 4),
                close=round(close_p, 4),
                volume=round(volume, 2),
                funding_8h=round(funding, 6),
                x_sentiment=round(sentiment, 4),
                x_velocity=round(velocity, 3),
            )
        )
        price = close_p

    return bars
