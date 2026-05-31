"""Backtest engine using real CryptoCompare data"""
import json
import math
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Optional

from ..core.config import DATA_DIR, SIMULATION_CONFIG
from ..models.schemas import (
    BacktestRequest, BacktestResult, BacktestTrade,
    StrategyResponse, SignalType,
)
from ..strategies.builtin import generate_signals
from ..services.market import get_candles, get_hourly_candles, get_5min_candles, get_15min_candles


# ==================== Real Data ====================

def fetch_candles_real(pair: str, start_date: str, end_date: str, timeframe: str) -> List[dict]:
    """
    Fetch real OHLCV data from CryptoCompare for a specific date range.
    Uses toTs parameter to fetch data ending at end_date, with pagination for hourly+ data.
    
    CryptoCompare data limits:
      - 5m: ~3 days (max ~864 candles)
      - 15m: ~3 days (max ~288 candles)  
      - 1h: ~2000 hours (~83 days), paginated beyond that
      - 1d: years of data
    
    Returns candles in backtest-compatible format: {timestamp, open, high, low, close, volume}
    """
    symbol = pair.split("/")[0]  # BTC/USDT -> BTC

    start_dt = datetime.strptime(start_date, "%Y-%m-%d")
    end_dt = datetime.strptime(end_date, "%Y-%m-%d") + timedelta(hours=23, minutes=59)
    days = (end_dt - start_dt).days + 1

    # End timestamp for toTs parameter (seconds since epoch)
    end_ts = int(end_dt.timestamp())
    now = datetime.utcnow()

    MAX_PER_PAGE = 2000

    if timeframe == "5m":
        # CryptoCompare only keeps ~3 days of 5m data
        max_days_5m = 3
        if days > max_days_5m:
            # Auto-adjust: fetch the most recent max_days_5m days
            print(f"[Backtest] 5m data only available for last {max_days_5m} days, adjusting range")
            start_dt = now - timedelta(days=max_days_5m)
            end_dt = now
            end_ts = int(end_dt.timestamp())

        total_needed = days * 288
        all_candles = []
        current_end_ts = end_ts

        while total_needed > 0:
            batch = min(total_needed, MAX_PER_PAGE)
            raw = get_5min_candles(symbol, batch, to_ts=current_end_ts)
            if not raw:
                break
            for c in raw:
                dt = datetime.strptime(c["time"], "%Y-%m-%d %H:%M")
                if start_dt <= dt <= end_dt:
                    all_candles.append({
                        "timestamp": dt.isoformat(),
                        "open": c["open"], "high": c["high"],
                        "low": c["low"], "close": c["close"],
                        "volume": c["volume"],
                    })
            earliest = datetime.strptime(raw[0]["time"], "%Y-%m-%d %H:%M")
            current_end_ts = int(earliest.timestamp()) - 60
            total_needed -= batch
            if len(raw) < batch:
                break
            if earliest < start_dt:
                break

        # Sort by timestamp ascending
        all_candles.sort(key=lambda x: x["timestamp"])
        return all_candles

    elif timeframe == "15m":
        # CryptoCompare only keeps ~3 days of 15m data
        max_days_15m = 3
        if days > max_days_15m:
            print(f"[Backtest] 15m data only available for last {max_days_15m} days, adjusting range")
            start_dt = now - timedelta(days=max_days_15m)
            end_dt = now
            end_ts = int(end_dt.timestamp())

        total_needed = days * 96
        all_candles = []
        current_end_ts = end_ts

        while total_needed > 0:
            batch = min(total_needed, MAX_PER_PAGE)
            raw = get_15min_candles(symbol, batch, to_ts=current_end_ts)
            if not raw:
                break
            for c in raw:
                dt = datetime.strptime(c["time"], "%Y-%m-%d %H:%M")
                if start_dt <= dt <= end_dt:
                    all_candles.append({
                        "timestamp": dt.isoformat(),
                        "open": c["open"], "high": c["high"],
                        "low": c["low"], "close": c["close"],
                        "volume": c["volume"],
                    })
            earliest = datetime.strptime(raw[0]["time"], "%Y-%m-%d %H:%M")
            current_end_ts = int(earliest.timestamp()) - 60
            total_needed -= batch
            if len(raw) < batch:
                break
            if earliest < start_dt:
                break

        all_candles.sort(key=lambda x: x["timestamp"])
        return all_candles

    elif timeframe in ("1h", "4h"):
        # Hourly data: paginated, up to 2000 hours per request (~83 days)
        total_hours = days * 24
        all_candles = []
        current_end_ts = end_ts

        while total_hours > 0:
            batch = min(total_hours, MAX_PER_PAGE)
            raw = get_hourly_candles(symbol, batch, to_ts=current_end_ts)
            if not raw:
                break
            for c in raw:
                dt = datetime.strptime(c["time"], "%Y-%m-%d %H:%M")
                if start_dt <= dt <= end_dt:
                    if timeframe == "4h":
                        if dt.hour % 4 == 0:
                            all_candles.append({
                                "timestamp": dt.isoformat(),
                                "open": c["open"], "high": c["high"],
                                "low": c["low"], "close": c["close"],
                                "volume": c["volume"],
                            })
                    else:
                        all_candles.append({
                            "timestamp": dt.isoformat(),
                            "open": c["open"], "high": c["high"],
                            "low": c["low"], "close": c["close"],
                            "volume": c["volume"],
                        })
            earliest = datetime.strptime(raw[0]["time"], "%Y-%m-%d %H:%M")
            current_end_ts = int(earliest.timestamp()) - 60
            total_hours -= batch
            if len(raw) < batch:
                break
            if earliest < start_dt:
                break

        all_candles.sort(key=lambda x: x["timestamp"])
        return all_candles

    else:
        # Daily data — no pagination needed (2000 days = 5.5 years)
        to_ts_daily = int(end_dt.timestamp())
        raw = get_candles(symbol, days, to_ts=to_ts_daily)
        candles = []
        for c in raw:
            dt = datetime.strptime(c["date"], "%Y-%m-%d")
            if start_dt <= dt <= end_dt:
                candles.append({
                    "timestamp": dt.isoformat(),
                    "open": c["open"], "high": c["high"],
                    "low": c["low"], "close": c["close"],
                    "volume": c["volume"],
                })
        return candles


def get_candles_for_backtest(pair: str, start_date: str, end_date: str, timeframe: str) -> List[dict]:
    """
    Get candlestick data for backtest.
    Priority: real CryptoCompare data > local cache > error.
    """
    cache_file = DATA_DIR / "backtest_cache" / f"{pair.replace('/', '_')}_{start_date}_{end_date}_{timeframe}.json"
    cache_file.parent.mkdir(parents=True, exist_ok=True)

    if cache_file.exists():
        with open(cache_file, "r") as f:
            return json.load(f)

    candles = fetch_candles_real(pair, start_date, end_date, timeframe)
    if candles:
        with open(cache_file, "w") as f:
            json.dump(candles, f)
    return candles


# ==================== Backtest Engine ====================

def run_backtest(
    strategy: StrategyResponse,
    request: BacktestRequest,
) -> BacktestResult:
    """Run backtest"""
    all_trades = []
    equity_curve = []
    capital = request.initial_capital

    for pair in strategy.pairs:
        candles = get_candles_for_backtest(pair, request.start_date, request.end_date, request.timeframe)
        signals = generate_signals(strategy.strategy_type, candles, strategy.params)

        position = None
        for i in range(len(candles)):
            candle = candles[i]
            signal = signals[i]

            if signal == "buy" and position is None:
                # Open position
                stake = min(strategy.stake_amount, capital * 0.3)
                amount = stake / candle["close"]
                fee = stake * SIMULATION_CONFIG["fee_rate"]
                capital -= (stake + fee)
                position = {
                    "pair": pair,
                    "open_date": candle["timestamp"],
                    "open_price": candle["close"],
                    "amount": amount,
                    "cost": stake,
                    "fee_entry": fee,
                }

            elif signal == "sell" and position is not None:
                # Close position
                revenue = position["amount"] * candle["close"]
                fee = revenue * SIMULATION_CONFIG["fee_rate"]
                profit_abs = revenue - position["cost"] - fee - position["fee_entry"]
                profit_pct = profit_abs / position["cost"] * 100

                open_dt = datetime.fromisoformat(position["open_date"])
                close_dt = datetime.fromisoformat(candle["timestamp"])
                duration = (close_dt - open_dt).total_seconds() / 3600

                trade = BacktestTrade(
                    pair=pair,
                    open_date=position["open_date"],
                    close_date=candle["timestamp"],
                    open_price=position["open_price"],
                    close_price=candle["close"],
                    profit_pct=round(profit_pct, 2),
                    profit_abs=round(profit_abs, 2),
                    signal=SignalType.SELL,
                    duration_hours=round(duration, 1),
                )
                all_trades.append(trade)
                capital += (revenue - fee)
                position = None

            # Record equity curve
            equity_curve.append({
                "date": candle["timestamp"],
                "equity": round(capital + (position["amount"] * candle["close"] if position else 0), 2),
            })

    # Statistics
    total_trades = len(all_trades)
    winning = sum(1 for t in all_trades if t.profit_pct > 0)
    losing = total_trades - winning

    final_capital = capital
    total_profit_pct = (final_capital - request.initial_capital) / request.initial_capital * 100

    # Max drawdown
    peak = request.initial_capital
    max_dd = 0
    for pt in equity_curve:
        peak = max(peak, pt["equity"])
        dd = (peak - pt["equity"]) / peak * 100
        max_dd = max(max_dd, dd)

    # Simplified Sharpe ratio
    if len(equity_curve) > 1:
        returns = []
        for i in range(1, len(equity_curve)):
            r = (equity_curve[i]["equity"] - equity_curve[i-1]["equity"]) / equity_curve[i-1]["equity"]
            returns.append(r)
        avg_r = sum(returns) / len(returns) if returns else 0
        std_r = (sum((x - avg_r)**2 for x in returns) / len(returns)) ** 0.5 if returns else 1
        # Timeframe-aware annualization
        if request.timeframe == "5m":
            ann_factor = math.sqrt(365 * 24 * 12)  # 5-min bars
        elif request.timeframe == "15m":
            ann_factor = math.sqrt(365 * 24 * 4)   # 15-min bars
        elif request.timeframe == "1h":
            ann_factor = math.sqrt(365 * 24)        # hourly bars
        else:
            ann_factor = math.sqrt(365)             # daily bars
        sharpe = (avg_r / std_r) * ann_factor if std_r > 0 else 0
    else:
        sharpe = 0

    # Monthly returns
    monthly = {}
    for pt in equity_curve:
        month = pt["date"][:7]
        monthly[month] = pt["equity"]
    monthly_list = []
    months = sorted(monthly.keys())
    for i, m in enumerate(months):
        if i == 0:
            ret = (monthly[m] - request.initial_capital) / request.initial_capital * 100
        else:
            ret = (monthly[m] - monthly[months[i-1]]) / monthly[months[i-1]] * 100
        monthly_list.append({"month": m, "return_pct": round(ret, 2)})

    return BacktestResult(
        strategy_id=strategy.id,
        strategy_name=strategy.name,
        timeframe=request.timeframe,
        start_date=request.start_date,
        end_date=request.end_date,
        initial_capital=request.initial_capital,
        final_capital=round(final_capital, 2),
        total_profit_pct=round(total_profit_pct, 2),
        total_profit_abs=round(final_capital - request.initial_capital, 2),
        total_trades=total_trades,
        winning_trades=winning,
        losing_trades=losing,
        win_rate=round(winning / total_trades, 4) if total_trades > 0 else 0,
        max_drawdown_pct=round(max_dd, 2),
        sharpe_ratio=round(sharpe, 2),
        trades=all_trades,
        equity_curve=equity_curve[::max(1, len(equity_curve)//500)],  # Sample 500 points
        monthly_returns=monthly_list,
        created_at=datetime.now().isoformat(),
    )
