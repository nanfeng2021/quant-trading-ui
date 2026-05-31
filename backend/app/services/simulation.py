"""
Paper Trading Simulation Engine
Runs real-time strategy signals on live market data without actual trading.
"""
import json
import uuid
import threading
import time
from datetime import datetime
from typing import List, Optional, Dict

from ..core.config import DATA_DIR, SIMULATION_CONFIG
from ..models.schemas import (
    StrategyResponse, SignalType, SimulatedTrade, SimulationStatus
)
from ..strategies.builtin import generate_signals
from ..services.market import get_tickers, get_ticker
from ..services.store import store


class SimulationEngine:
    """Real-time paper trading engine"""

    def __init__(self):
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()

        # Simulation state
        self.strategy_id: Optional[str] = None
        self.strategy_name: str = ""
        self.capital: float = 0.0
        self.initial_capital: float = 0.0
        self.total_trades: int = 0
        self.winning_trades: int = 0
        self.open_positions: List[dict] = []  # [{pair, side, entry_price, amount, cost, opened_at}]
        self.trade_history: List[dict] = []
        self.pnl_history: List[dict] = []
        self.candle_buffer: Dict[str, List[dict]] = {}  # pair -> recent candles
        self.started_at: Optional[str] = None
        self.timeframe: str = "5m"
        self.poll_interval: int = 60  # seconds between checks

        # Load persisted state
        self._load_state()

    def _state_file(self):
        return DATA_DIR / "simulation_state.json"

    def _load_state(self):
        f = self._state_file()
        if f.exists():
            try:
                with open(f, "r") as fh:
                    data = json.load(fh)
                self.strategy_id = data.get("strategy_id")
                self.strategy_name = data.get("strategy_name", "")
                self.capital = data.get("capital", 0)
                self.initial_capital = data.get("initial_capital", 0)
                self.total_trades = data.get("total_trades", 0)
                self.winning_trades = data.get("winning_trades", 0)
                self.open_positions = data.get("open_positions", [])
                self.trade_history = data.get("trade_history", [])[-200:]  # Keep last 200
                self.pnl_history = data.get("pnl_history", [])[-500:]
                self.started_at = data.get("started_at")
                self.timeframe = data.get("timeframe", "5m")
            except Exception:
                pass

    def _save_state(self):
        data = {
            "strategy_id": self.strategy_id,
            "strategy_name": self.strategy_name,
            "capital": self.capital,
            "initial_capital": self.initial_capital,
            "total_trades": self.total_trades,
            "winning_trades": self.winning_trades,
            "open_positions": self.open_positions,
            "trade_history": self.trade_history[-200:],
            "pnl_history": self.pnl_history[-500:],
            "started_at": self.started_at,
            "timeframe": self.timeframe,
            "is_running": self._running,
        }
        with open(self._state_file(), "w") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

    def get_status(self) -> dict:
        """Get current simulation status"""
        total_value = self.capital
        for pos in self.open_positions:
            ticker = get_ticker(pos["pair"])
            if ticker:
                total_value += pos["amount"] * ticker["last"]
            else:
                total_value += pos["amount"] * pos["entry_price"]

        pnl = total_value - self.initial_capital
        pnl_pct = (pnl / self.initial_capital * 100) if self.initial_capital > 0 else 0

        win_rate = (self.winning_trades / self.total_trades * 100) if self.total_trades > 0 else 0

        return {
            "is_running": self._running,
            "strategy_id": self.strategy_id,
            "strategy_name": self.strategy_name,
            "timeframe": self.timeframe,
            "initial_capital": self.initial_capital,
            "capital": round(self.capital, 2),
            "total_value": round(total_value, 2),
            "pnl": round(pnl, 2),
            "pnl_pct": round(pnl_pct, 2),
            "total_trades": self.total_trades,
            "winning_trades": self.winning_trades,
            "win_rate": round(win_rate, 1),
            "open_positions": self.open_positions,
            "recent_trades": self.trade_history[-20:],
            "pnl_history": self.pnl_history[-100:],
            "started_at": self.started_at,
        }

    def start(self, strategy_id: str, timeframe: str = "5m", capital: float = 10000.0):
        """Start paper trading for a strategy"""
        with self._lock:
            if self._running:
                return {"error": "Simulation already running. Stop it first."}

            strategy = store.get_strategy(strategy_id)
            if not strategy:
                return {"error": f"Strategy {strategy_id} not found"}

            # Reset or initialize
            self.strategy_id = strategy_id
            self.strategy_name = strategy.name
            self.initial_capital = capital
            self.capital = capital
            self.total_trades = 0
            self.winning_trades = 0
            self.open_positions = []
            self.trade_history = []
            self.pnl_history = []
            self.timeframe = timeframe
            self.started_at = datetime.now().isoformat()

            # Initialize candle buffer with recent historical data
            self._init_candles(strategy)

            self._running = True
            self._thread = threading.Thread(target=self._run_loop, daemon=True)
            self._thread.start()
            self._save_state()

            return {"status": "started", "strategy": strategy.name, "capital": capital}

    def stop(self):
        """Stop paper trading and close all positions at market"""
        with self._lock:
            if not self._running:
                return {"error": "No simulation running"}

            self._running = False
            # Force-close all open positions
            self._close_all_positions()
            self._save_state()

            return {
                "status": "stopped",
                "total_trades": self.total_trades,
                "pnl": round(self.capital - self.initial_capital, 2),
                "final_capital": round(self.capital, 2),
            }

    def reset(self):
        """Reset simulation completely"""
        with self._lock:
            self._running = False
            self.strategy_id = None
            self.strategy_name = ""
            self.capital = 0
            self.initial_capital = 0
            self.total_trades = 0
            self.winning_trades = 0
            self.open_positions = []
            self.trade_history = []
            self.pnl_history = []
            self.started_at = None
            self._save_state()
            return {"status": "reset"}

    # ==================== Internal Logic ====================

    def _init_candles(self, strategy: StrategyResponse):
        """Initialize candle buffer with recent market data for signal generation"""
        from ..services.market import get_5min_candles, get_15min_candles, get_hourly_candles

        for pair in strategy.pairs:
            symbol = pair.split("/")[0]
            try:
                if self.timeframe == "5m":
                    raw = get_5min_candles(symbol, 200)
                elif self.timeframe == "15m":
                    raw = get_15min_candles(symbol, 200)
                else:
                    raw = get_hourly_candles(symbol, 200)

                candles = []
                for c in raw:
                    candles.append({
                        "timestamp": c["time"],
                        "open": c["open"],
                        "high": c["high"],
                        "low": c["low"],
                        "close": c["close"],
                        "volume": c.get("volume", 0),
                    })
                self.candle_buffer[pair] = candles[-200:]
            except Exception as e:
                print(f"[Sim] Failed to init candles for {pair}: {e}")
                self.candle_buffer[pair] = []

    def _run_loop(self):
        """Main simulation loop running in background thread"""
        while self._running:
            try:
                self._tick()
            except Exception as e:
                print(f"[Sim] Error in tick: {e}")
            time.sleep(self.poll_interval)

    def _tick(self):
        """Single simulation tick — fetch data, generate signals, execute trades"""
        strategy = store.get_strategy(self.strategy_id)
        if not strategy:
            self._running = False
            return

        for pair in strategy.pairs:
            self._process_pair(pair, strategy)

        # Record PnL snapshot
        self._record_pnl()
        self._save_state()

    def _process_pair(self, pair: str, strategy: StrategyResponse):
        """Process signals for a single pair"""
        ticker = get_ticker(pair)
        if not ticker:
            return

        # Add latest candle to buffer
        latest_candle = {
            "timestamp": datetime.now().isoformat(),
            "open": ticker["last"],
            "high": ticker.get("high24h", ticker["last"]),
            "low": ticker.get("low24h", ticker["last"]),
            "close": ticker["last"],
            "volume": ticker.get("volume24h", 0),
        }

        if pair not in self.candle_buffer:
            self.candle_buffer[pair] = []
        self.candle_buffer[pair].append(latest_candle)

        # Keep buffer manageable
        if len(self.candle_buffer[pair]) > 300:
            self.candle_buffer[pair] = self.candle_buffer[pair][-200:]

        candles = self.candle_buffer[pair]
        if len(candles) < 30:
            return  # Not enough data for signals

        # Generate signals
        signals = generate_signals(strategy.strategy_type, candles, strategy.params)
        latest_signal = signals[-1] if signals else "hold"

        current_price = ticker["last"]

        if latest_signal == "buy":
            self._execute_buy(pair, current_price, strategy)
        elif latest_signal == "sell":
            self._execute_sell(pair, current_price)

    def _execute_buy(self, pair: str, price: float, strategy: StrategyResponse):
        """Execute a paper buy"""
        # Check if already have position for this pair
        for pos in self.open_positions:
            if pos["pair"] == pair:
                return  # Already in position

        # Check max open trades
        if len(self.open_positions) >= strategy.max_open_trades:
            return

        stake = min(strategy.stake_amount, self.capital * 0.3)
        if stake < 10:
            return  # Too little capital

        # Apply slippage
        fill_price = price * (1 + SIMULATION_CONFIG["slippage"])
        fee = stake * SIMULATION_CONFIG["fee_rate"]
        amount = (stake - fee) / fill_price

        self.capital -= stake
        position = {
            "pair": pair,
            "side": "long",
            "entry_price": round(fill_price, 8),
            "amount": round(amount, 8),
            "cost": round(stake, 2),
            "fee": round(fee, 4),
            "opened_at": datetime.now().isoformat(),
        }
        self.open_positions.append(position)

        trade = {
            "id": str(uuid.uuid4())[:8],
            "pair": pair,
            "side": "buy",
            "price": round(fill_price, 8),
            "amount": round(amount, 8),
            "cost": round(stake, 2),
            "fee": round(fee, 4),
            "timestamp": datetime.now().isoformat(),
        }
        self.trade_history.append(trade)

    def _execute_sell(self, pair: str, price: float):
        """Execute a paper sell for an open position"""
        for i, pos in enumerate(self.open_positions):
            if pos["pair"] == pair:
                # Apply slippage
                fill_price = price * (1 - SIMULATION_CONFIG["slippage"])
                revenue = pos["amount"] * fill_price
                fee = revenue * SIMULATION_CONFIG["fee_rate"]
                net_revenue = revenue - fee

                # Calculate PnL
                pnl = net_revenue - pos["cost"]
                pnl_pct = (pnl / pos["cost"] * 100) if pos["cost"] > 0 else 0

                self.capital += net_revenue
                self.total_trades += 1
                if pnl > 0:
                    self.winning_trades += 1

                trade = {
                    "id": str(uuid.uuid4())[:8],
                    "pair": pair,
                    "side": "sell",
                    "price": round(fill_price, 8),
                    "amount": pos["amount"],
                    "cost": round(net_revenue, 2),
                    "fee": round(fee, 4),
                    "pnl": round(pnl, 2),
                    "pnl_pct": round(pnl_pct, 2),
                    "opened_at": pos["opened_at"],
                    "closed_at": datetime.now().isoformat(),
                    "timestamp": datetime.now().isoformat(),
                }
                self.trade_history.append(trade)
                self.open_positions.pop(i)
                break

    def _close_all_positions(self):
        """Force-close all positions at current market price"""
        for pos in list(self.open_positions):
            ticker = get_ticker(pos["pair"])
            price = ticker["last"] if ticker else pos["entry_price"]
            self._execute_sell(pos["pair"], price)

    def _record_pnl(self):
        """Record current PnL snapshot for equity curve"""
        total_value = self.capital
        for pos in self.open_positions:
            ticker = get_ticker(pos["pair"])
            if ticker:
                total_value += pos["amount"] * ticker["last"]
            else:
                total_value += pos["amount"] * pos["entry_price"]

        self.pnl_history.append({
            "timestamp": datetime.now().isoformat(),
            "capital": round(self.capital, 2),
            "total_value": round(total_value, 2),
            "pnl": round(total_value - self.initial_capital, 2),
            "positions": len(self.open_positions),
        })


# Singleton
simulation = SimulationEngine()
