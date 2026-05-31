"""Data model definitions"""
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from enum import Enum


class StrategyStatus(str, Enum):
    STOPPED = "stopped"
    RUNNING = "running"
    PAUSED = "paused"


class SignalType(str, Enum):
    BUY = "buy"
    SELL = "sell"
    HOLD = "hold"


# ============ Strategy ============

class StrategyCreate(BaseModel):
    """Create strategy request"""
    name: str = Field(..., min_length=1, max_length=50, description="Strategy name")
    description: str = Field("", description="Strategy description")
    strategy_type: str = Field("rsi", description="Strategy type: rsi / macd / bollinger / grid / custom")
    params: dict = Field(default_factory=dict, description="Strategy parameters")
    pairs: List[str] = Field(default_factory=lambda: ["BTC/USDT"], description="Trading pairs")
    stake_amount: float = Field(100.0, description="Stake amount USDT")
    max_open_trades: int = Field(3, description="Max open trades")


class StrategyResponse(BaseModel):
    """Strategy response"""
    id: str
    name: str
    description: str
    strategy_type: str
    params: dict
    pairs: List[str]
    stake_amount: float
    max_open_trades: int
    status: StrategyStatus = StrategyStatus.STOPPED
    created_at: str
    updated_at: str


class StrategyUpdate(BaseModel):
    """Update strategy request"""
    name: Optional[str] = None
    description: Optional[str] = None
    params: Optional[dict] = None
    pairs: Optional[List[str]] = None
    stake_amount: Optional[float] = None
    max_open_trades: Optional[int] = None


# ============ Backtest ============

class BacktestRequest(BaseModel):
    """Backtest request"""
    strategy_id: str
    start_date: str = Field(..., description="Start date YYYY-MM-DD")
    end_date: str = Field(..., description="End date YYYY-MM-DD")
    timeframe: str = Field("1h", description="Timeframe: 1m/5m/15m/1h/4h/1d")
    initial_capital: float = Field(10000.0, description="Initial capital USDT")


class BacktestTrade(BaseModel):
    """Single backtest trade"""
    pair: str
    open_date: str
    close_date: str
    open_price: float
    close_price: float
    profit_pct: float
    profit_abs: float
    signal: SignalType
    duration_hours: float


class BacktestResult(BaseModel):
    """Backtest result"""
    strategy_id: str
    strategy_name: str
    timeframe: str
    start_date: str
    end_date: str
    initial_capital: float
    final_capital: float
    total_profit_pct: float
    total_profit_abs: float
    total_trades: int
    winning_trades: int
    losing_trades: int
    win_rate: float
    max_drawdown_pct: float
    sharpe_ratio: float
    trades: List[BacktestTrade]
    equity_curve: List[dict]  # [{date, equity}]
    monthly_returns: List[dict]  # [{month, return_pct}]
    created_at: str


# ============ Paper Trading ============

class SimulatedTrade(BaseModel):
    """Paper trade"""
    id: str
    pair: str
    side: SignalType
    price: float
    amount: float
    cost: float
    fee: float
    timestamp: str
    pnl: Optional[float] = None


class SimulationStatus(BaseModel):
    """Paper trading status"""
    strategy_id: str
    strategy_name: str
    is_running: bool
    capital: float
    total_trades: int
    open_positions: List[dict]
    recent_trades: List[SimulatedTrade]
    pnl_history: List[dict]  # [{timestamp, pnl, capital}]
    started_at: Optional[str] = None


# ============ History ============

class HistoryRecord(BaseModel):
    """Strategy adjustment / backtest history record"""
    id: str
    record_type: str  # "strategy_create" | "strategy_update" | "strategy_delete" | "backtest"
    strategy_id: Optional[str] = None
    strategy_name: Optional[str] = None
    description: str = ""
    # Snapshot of strategy params at time of record
    params: Optional[dict] = None
    pairs: Optional[List[str]] = None
    stake_amount: Optional[float] = None
    # Backtest-specific fields
    timeframe: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    initial_capital: Optional[float] = None
    final_capital: Optional[float] = None
    total_profit_pct: Optional[float] = None
    total_profit_abs: Optional[float] = None
    total_trades: Optional[int] = None
    winning_trades: Optional[int] = None
    losing_trades: Optional[int] = None
    win_rate: Optional[float] = None
    max_drawdown_pct: Optional[float] = None
    sharpe_ratio: Optional[float] = None
    created_at: str


class HistoryCreateRequest(BaseModel):
    """Manual history record creation (optional)"""
    record_type: str
    strategy_id: Optional[str] = None
    description: str = ""


# ============ Dashboard ============

class DashboardOverview(BaseModel):
    """Dashboard overview"""
    total_strategies: int
    running_strategies: int
    total_backtests: int
    total_capital: float
    total_pnl: float
    win_rate: float
    recent_trades: List[dict]
    strategy_performance: List[dict]
