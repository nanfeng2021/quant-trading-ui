"""
Market data service using CryptoCompare public API.
Fetches real-time prices and historical OHLCV data.
"""
import time
import json
import requests
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from pathlib import Path

from ..core.config import DATA_DIR

BASE_URL = "https://min-api.cryptocompare.com"
HEADERS = {"User-Agent": "QuantTradingUI/1.0"}

# Cache duration in seconds (5 minutes)
CACHE_TTL = 300


class MarketCache:
    """Simple file-based cache for market data."""

    def __init__(self):
        self.cache_dir = DATA_DIR / "market_cache"
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def get(self, key: str) -> Optional[dict]:
        path = self.cache_dir / f"{key}.json"
        if path.exists():
            data = json.loads(path.read_text())
            if time.time() - data.get("ts", 0) < CACHE_TTL:
                return data.get("payload")
        return None

    def set(self, key: str, payload: dict):
        path = self.cache_dir / f"{key}.json"
        path.write_text(json.dumps({"ts": time.time(), "payload": payload}))


cache = MarketCache()


def get_tickers() -> List[dict]:
    """Get real-time ticker data for all trading pairs."""
    cached = cache.get("tickers_all")
    if cached:
        return cached

    symbols = "BTC,ETH,SOL,DOGE,XRP"
    try:
        r = requests.get(
            f"{BASE_URL}/data/pricemultifull",
            params={"fsyms": symbols, "tsyms": "USD"},
            headers=HEADERS,
            timeout=10,
        )
        r.raise_for_status()
        raw = r.json()["RAW"]

        pair_map = {
            "BTC": "BTC/USDT",
            "ETH": "ETH/USDT",
            "SOL": "SOL/USDT",
            "DOGE": "DOGE/USDT",
            "XRP": "XRP/USDT",
        }

        tickers = []
        for sym, pair_name in pair_map.items():
            if sym in raw and "USD" in raw[sym]:
                d = raw[sym]["USD"]
                tickers.append({
                    "symbol": pair_name,
                    "last": d["PRICE"],
                    "change24h": d["CHANGEPCT24HOUR"],
                    "high24h": d["HIGH24HOUR"],
                    "low24h": d["LOW24HOUR"],
                    "volume24h": d["TOTALVOLUME24HTO"],
                    "marketCap": d.get("MKTCAP", 0),
                    "supply": d.get("SUPPLY", 0),
                    "timestamp": d["LASTUPDATE"],
                })

        cache.set("tickers_all", tickers)
        return tickers
    except Exception as e:
        print(f"[Market] Failed to fetch tickers: {e}")
        return []


def get_ticker(symbol: str) -> Optional[dict]:
    """Get ticker for a single symbol (e.g. 'BTC' or 'BTC/USDT')."""
    sym = symbol.split("/")[0] if "/" in symbol else symbol
    tickers = get_tickers()
    for t in tickers:
        if t["symbol"].startswith(sym):
            return t
    return None


def get_candles(symbol: str, days: int = 30, to_ts: int = None) -> List[dict]:
    """
    Get historical daily OHLCV candles.
    Returns list of {date, open, high, low, close, volume}.
    to_ts: Unix timestamp — fetch candles ending at this time.
    """
    sym = symbol.split("/")[0] if "/" in symbol else symbol
    cache_key = f"candles_{sym}_{days}d_{to_ts or 'now'}"
    cached = cache.get(cache_key)
    if cached:
        return cached

    try:
        params = {"fsym": sym, "tsym": "USD", "limit": days}
        if to_ts:
            params["toTs"] = to_ts
        r = requests.get(
            f"{BASE_URL}/data/v2/histoday",
            params=params,
            headers=HEADERS,
            timeout=10,
        )
        r.raise_for_status()
        data = r.json()["Data"]["Data"]

        candles = []
        for d in data:
            candles.append({
                "date": datetime.utcfromtimestamp(d["time"]).strftime("%Y-%m-%d"),
                "open": d["open"],
                "high": d["high"],
                "low": d["low"],
                "close": d["close"],
                "volume": d["volumefrom"],
            })

        cache.set(cache_key, candles)
        return candles
    except Exception as e:
        print(f"[Market] Failed to fetch candles for {symbol}: {e}")
        return []


def get_5min_candles(symbol: str, limit: int = 288, to_ts: int = None) -> List[dict]:
    """
    Get historical 5-minute OHLCV candles (max 2000 from CryptoCompare).
    Returns list of {time, open, high, low, close, volume}.
    to_ts: Unix timestamp — fetch candles ending at this time.
    """
    sym = symbol.split("/")[0] if "/" in symbol else symbol
    cache_key = f"candles_{sym}_{limit}m5_{to_ts or 'now'}"
    cached = cache.get(cache_key)
    if cached:
        return cached

    try:
        params = {"fsym": sym, "tsym": "USD", "limit": min(limit, 2000), "aggregate": 5}
        if to_ts:
            params["toTs"] = to_ts
        r = requests.get(
            f"{BASE_URL}/data/v2/histominute",
            params=params,
            headers=HEADERS,
            timeout=10,
        )
        r.raise_for_status()
        data = r.json()["Data"]["Data"]

        candles = []
        for d in data:
            candles.append({
                "time": datetime.utcfromtimestamp(d["time"]).strftime("%Y-%m-%d %H:%M"),
                "open": d["open"],
                "high": d["high"],
                "low": d["low"],
                "close": d["close"],
                "volume": d["volumefrom"],
            })

        cache.set(cache_key, candles)
        return candles
    except Exception as e:
        print(f"[Market] Failed to fetch 5-min candles for {symbol}: {e}")
        return []




def get_15min_candles(symbol: str, limit: int = 96, to_ts: int = None) -> List[dict]:
    """
    Get historical 15-minute OHLCV candles.
    Uses CryptoCompare histominute with aggregate=15.
    max 2000 from CryptoCompare.
    Returns list of {time, open, high, low, close, volume}.
    to_ts: Unix timestamp — fetch candles ending at this time.
    """
    sym = symbol.split("/")[0] if "/" in symbol else symbol
    cache_key = f"candles_{sym}_{limit}m15_{to_ts or 'now'}"
    cached = cache.get(cache_key)
    if cached:
        return cached

    try:
        params = {"fsym": sym, "tsym": "USD", "limit": min(limit, 2000), "aggregate": 15}
        if to_ts:
            params["toTs"] = to_ts
        r = requests.get(
            f"{BASE_URL}/data/v2/histominute",
            params=params,
            headers=HEADERS,
            timeout=10,
        )
        r.raise_for_status()
        data = r.json()["Data"]["Data"]

        candles = []
        for d in data:
            candles.append({
                "time": datetime.utcfromtimestamp(d["time"]).strftime("%Y-%m-%d %H:%M"),
                "open": d["open"],
                "high": d["high"],
                "low": d["low"],
                "close": d["close"],
                "volume": d["volumefrom"],
            })

        cache.set(cache_key, candles)
        return candles
    except Exception as e:
        print(f"[Market] Failed to fetch 15-min candles for {symbol}: {e}")
        return []


def get_hourly_candles(symbol: str, hours: int = 168, to_ts: int = None) -> List[dict]:
    """
    Get historical hourly OHLCV candles (max 2000 from CryptoCompare).
    Returns list of {time, open, high, low, close, volume}.
    to_ts: Unix timestamp — fetch candles ending at this time.
    """
    sym = symbol.split("/")[0] if "/" in symbol else symbol
    cache_key = f"candles_{sym}_{hours}h_{to_ts or 'now'}"
    cached = cache.get(cache_key)
    if cached:
        return cached

    try:
        params = {"fsym": sym, "tsym": "USD", "limit": min(hours, 2000)}
        if to_ts:
            params["toTs"] = to_ts
        r = requests.get(
            f"{BASE_URL}/data/v2/histohour",
            params=params,
            headers=HEADERS,
            timeout=10,
        )
        r.raise_for_status()
        data = r.json()["Data"]["Data"]

        candles = []
        for d in data:
            candles.append({
                "time": datetime.utcfromtimestamp(d["time"]).strftime("%Y-%m-%d %H:%M"),
                "open": d["open"],
                "high": d["high"],
                "low": d["low"],
                "close": d["close"],
                "volume": d["volumefrom"],
            })

        cache.set(cache_key, candles)
        return candles
    except Exception as e:
        print(f"[Market] Failed to fetch hourly candles for {symbol}: {e}")
        return []


def get_market_overview() -> dict:
    """Get a combined market overview for the dashboard."""
    tickers = get_tickers()
    if not tickers:
        return {"tickers": [], "totalMarketCap": 0, "totalVolume24h": 0}

    total_mcap = sum(t.get("marketCap", 0) for t in tickers)
    total_vol = sum(t.get("volume24h", 0) for t in tickers)

    return {
        "tickers": tickers,
        "totalMarketCap": total_mcap,
        "totalVolume24h": total_vol,
        "updated": datetime.utcnow().isoformat(),
    }
