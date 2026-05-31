"""Dashboard API — real market data via CryptoCompare"""
from fastapi import APIRouter, Query

from ..services.store import store
from ..services.market import get_tickers, get_candles, get_market_overview, get_ticker
from ..core.config import DEFAULT_PAIRS

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/overview")
def get_overview():
    """Dashboard overview with real market data"""
    store_overview = store.get_overview()
    market = get_market_overview()

    # Merge store overview stats with market data
    return {
        **store_overview,
        "tickers": market["tickers"],
        "totalMarketCap": market["totalMarketCap"],
        "totalVolume24h": market["totalVolume24h"],
        "marketUpdated": market["updated"],
    }


@router.get("/pairs")
def get_pairs():
    """Available trading pairs"""
    return {"pairs": DEFAULT_PAIRS}


@router.get("/tickers")
def get_all_tickers():
    """Get real-time ticker data for all pairs"""
    return {"tickers": get_tickers()}


@router.get("/ticker")
def get_single_ticker(pair: str = Query("BTC/USDT")):
    """Get real-time ticker for a single pair"""
    t = get_ticker(pair)
    if not t:
        return {"error": "Pair not found"}
    return t


@router.get("/candles")
def get_candle_data(pair: str = Query("BTC/USDT"), days: int = Query(30)):
    """Get real historical candlestick data via CryptoCompare"""
    candles = get_candles(pair, days)
    return {"pair": pair, "candles": candles}
