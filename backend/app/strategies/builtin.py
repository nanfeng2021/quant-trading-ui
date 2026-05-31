"""Built-in strategy implementations"""
import numpy as np
from typing import List, Dict


def calculate_rsi(closes: List[float], period: int = 14) -> List[float]:
    """Calculate RSI indicator"""
    deltas = np.diff(closes)
    gains = np.where(deltas > 0, deltas, 0)
    losses = np.where(deltas < 0, -deltas, 0)

    avg_gain = np.zeros(len(closes))
    avg_loss = np.zeros(len(closes))

    if len(gains) < period:
        return [50.0] * len(closes)

    avg_gain[period] = np.mean(gains[:period])
    avg_loss[period] = np.mean(losses[:period])

    for i in range(period + 1, len(closes)):
        avg_gain[i] = (avg_gain[i-1] * (period - 1) + gains[i-1]) / period
        avg_loss[i] = (avg_loss[i-1] * (period - 1) + losses[i-1]) / period

    rs = np.where(avg_loss > 0, avg_gain / avg_loss, 100)
    rsi = 100 - 100 / (1 + rs)
    rsi[:period] = 50.0
    return rsi.tolist()


def calculate_macd(closes: List[float], fast: int = 12, slow: int = 26, signal: int = 9) -> Dict:
    """Calculate MACD indicator"""
    prices = np.array(closes, dtype=float)

    def ema(data, period):
        alpha = 2 / (period + 1)
        result = np.zeros_like(data)
        result[0] = data[0]
        for i in range(1, len(data)):
            result[i] = alpha * data[i] + (1 - alpha) * result[i-1]
        return result

    ema_fast = ema(prices, fast)
    ema_slow = ema(prices, slow)
    macd_line = ema_fast - ema_slow
    signal_line = ema(macd_line, signal)
    histogram = macd_line - signal_line

    return {
        "macd": macd_line.tolist(),
        "signal": signal_line.tolist(),
        "histogram": histogram.tolist(),
    }


def calculate_bollinger(closes: List[float], period: int = 20, std_dev: float = 2.0) -> Dict:
    """Calculate Bollinger Bands"""
    prices = np.array(closes, dtype=float)
    middle = np.zeros_like(prices)
    upper = np.zeros_like(prices)
    lower = np.zeros_like(prices)

    for i in range(period - 1, len(prices)):
        window = prices[i - period + 1:i + 1]
        middle[i] = np.mean(window)
        std = np.std(window)
        upper[i] = middle[i] + std_dev * std
        lower[i] = middle[i] - std_dev * std

    return {
        "upper": upper.tolist(),
        "middle": middle.tolist(),
        "lower": lower.tolist(),
    }


def calculate_ema(closes: List[float], period: int) -> List[float]:
    """Calculate EMA indicator"""
    prices = np.array(closes, dtype=float)
    alpha = 2 / (period + 1)
    result = np.zeros_like(prices)
    result[0] = prices[0]
    for i in range(1, len(prices)):
        result[i] = alpha * prices[i] + (1 - alpha) * result[i-1]
    return result.tolist()


def calculate_stochastic(candles: List[dict], k_period: int = 14, d_period: int = 3) -> Dict:
    """Calculate Stochastic Oscillator (%K and %D)"""
    highs = [c["high"] for c in candles]
    lows = [c["low"] for c in candles]
    closes = [c["close"] for c in candles]
    n = len(closes)

    k_values = [50.0] * n
    for i in range(k_period - 1, n):
        period_high = max(highs[i - k_period + 1:i + 1])
        period_low = min(lows[i - k_period + 1:i + 1])
        if period_high != period_low:
            k_values[i] = ((closes[i] - period_low) / (period_high - period_low)) * 100
        else:
            k_values[i] = 50.0

    # %D = SMA of %K
    d_values = [50.0] * n
    for i in range(d_period - 1, n):
        d_values[i] = np.mean(k_values[i - d_period + 1:i + 1])

    return {"k": k_values, "d": d_values}


def calculate_atr(candles: List[dict], period: int = 14) -> List[float]:
    """Calculate Average True Range"""
    n = len(candles)
    if n < 2:
        return [0.0] * n
    tr_list = [0.0] * n
    for i in range(1, n):
        h = candles[i]["high"]
        l = candles[i]["low"]
        pc = candles[i-1]["close"]
        tr_list[i] = max(h - l, abs(h - pc), abs(l - pc))

    atr = [0.0] * n
    if n >= period:
        atr[period-1] = np.mean(tr_list[1:period+1])
        for i in range(period, n):
            atr[i] = (atr[i-1] * (period - 1) + tr_list[i]) / period
    return atr


def generate_signals(strategy_type: str, candles: List[dict], params: dict) -> List[str]:
    """
    Generate trading signals based on strategy.
    candles: [{open, high, low, close, volume}]
    Returns: list of "buy" / "sell" / "hold"
    """
    closes = [c["close"] for c in candles]
    n = len(closes)
    signals = ["hold"] * n

    if strategy_type == "rsi":
        period = params.get("period", 14)
        buy_threshold = params.get("buy_threshold", 30)
        sell_threshold = params.get("sell_threshold", 70)
        rsi = calculate_rsi(closes, period)
        for i in range(1, n):
            if rsi[i-1] < buy_threshold and rsi[i] >= buy_threshold:
                signals[i] = "buy"
            elif rsi[i-1] > sell_threshold and rsi[i] <= sell_threshold:
                signals[i] = "sell"

    elif strategy_type == "macd":
        fast = params.get("fast", 12)
        slow = params.get("slow", 26)
        signal_p = params.get("signal", 9)
        macd_data = calculate_macd(closes, fast, slow, signal_p)
        for i in range(1, n):
            if macd_data["histogram"][i-1] < 0 and macd_data["histogram"][i] >= 0:
                signals[i] = "buy"
            elif macd_data["histogram"][i-1] > 0 and macd_data["histogram"][i] <= 0:
                signals[i] = "sell"

    elif strategy_type == "bollinger":
        period = params.get("period", 20)
        std_dev = params.get("std_dev", 2.0)
        bb = calculate_bollinger(closes, period, std_dev)
        for i in range(period, n):
            if bb["lower"][i] > 0 and closes[i] < bb["lower"][i]:
                signals[i] = "buy"
            elif bb["upper"][i] > 0 and closes[i] > bb["upper"][i]:
                signals[i] = "sell"

    elif strategy_type == "grid":
        grid_size = params.get("grid_size", 0.02)  # 2%
        price_ref = closes[0]
        for i in range(1, n):
            change = (closes[i] - price_ref) / price_ref
            if change <= -grid_size:
                signals[i] = "buy"
            elif change >= grid_size:
                signals[i] = "sell"
            if signals[i] != "hold":
                price_ref = closes[i]

    elif strategy_type == "ema_cross":
        fast = params.get("fast", 9)
        slow = params.get("slow", 21)
        ema_fast = calculate_ema(closes, fast)
        ema_slow = calculate_ema(closes, slow)
        for i in range(1, n):
            if ema_fast[i-1] <= ema_slow[i-1] and ema_fast[i] > ema_slow[i]:
                signals[i] = "buy"
            elif ema_fast[i-1] >= ema_slow[i-1] and ema_fast[i] < ema_slow[i]:
                signals[i] = "sell"

    elif strategy_type == "stochastic":
        k_period = params.get("k_period", 14)
        d_period = params.get("d_period", 3)
        oversold = params.get("oversold", 20)
        overbought = params.get("overbought", 80)
        stoch = calculate_stochastic(candles, k_period, d_period)
        for i in range(1, n):
            # Buy: %K crosses above %D in oversold zone
            if stoch["k"][i-1] <= stoch["d"][i-1] and stoch["k"][i] > stoch["d"][i] and stoch["k"][i] < oversold + 10:
                signals[i] = "buy"
            # Sell: %K crosses below %D in overbought zone
            elif stoch["k"][i-1] >= stoch["d"][i-1] and stoch["k"][i] < stoch["d"][i] and stoch["k"][i] > overbought - 10:
                signals[i] = "sell"

    elif strategy_type == "momentum":
        lookback = params.get("lookback", 12)
        threshold = params.get("threshold", 0.03)  # 3% momentum
        atr_period = params.get("atr_period", 14)
        atr = calculate_atr(candles, atr_period)
        for i in range(lookback, n):
            momentum = (closes[i] - closes[i - lookback]) / closes[i - lookback]
            # Buy when strong positive momentum + ATR filter
            if momentum > threshold and atr[i] > 0:
                signals[i] = "buy"
            # Sell when momentum reverses
            elif momentum < -threshold:
                signals[i] = "sell"

    return signals
