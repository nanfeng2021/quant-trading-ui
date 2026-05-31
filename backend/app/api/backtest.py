"""Backtest API"""
from fastapi import APIRouter, HTTPException
import uuid
from datetime import datetime

from ..models.schemas import BacktestRequest, BacktestResult, HistoryRecord
from ..services.store import store
from ..services.backtest import run_backtest

router = APIRouter(prefix="/backtest", tags=["backtest"])


@router.post("/run", response_model=BacktestResult)
def run_backtest_api(req: BacktestRequest):
    """Run backtest"""
    strategy = store.get_strategy(req.strategy_id)
    if not strategy:
        raise HTTPException(404, "Strategy not found")

    result = run_backtest(strategy, req)
    store.save_backtest(result)
    
    # Record backtest in history
    record = HistoryRecord(
        id=str(uuid.uuid4())[:8],
        record_type="backtest",
        strategy_id=strategy.id,
        strategy_name=strategy.name,
        description=f"Backtest: {strategy.name} ({req.timeframe}, {req.start_date} ~ {req.end_date})",
        params=strategy.params,
        pairs=strategy.pairs,
        stake_amount=strategy.stake_amount,
        timeframe=req.timeframe,
        start_date=req.start_date,
        end_date=req.end_date,
        initial_capital=req.initial_capital,
        final_capital=result.final_capital,
        total_profit_pct=result.total_profit_pct,
        total_profit_abs=result.total_profit_abs,
        total_trades=result.total_trades,
        winning_trades=result.winning_trades,
        losing_trades=result.losing_trades,
        win_rate=result.win_rate,
        max_drawdown_pct=result.max_drawdown_pct,
        sharpe_ratio=result.sharpe_ratio,
        created_at=datetime.now().isoformat(),
    )
    store.add_history(record)
    
    return result


@router.get("/{sid}", response_model=BacktestResult)
def get_backtest(sid: str):
    """Get backtest result"""
    bt = store.get_backtest(sid)
    if not bt:
        raise HTTPException(404, "Backtest result not found")
    return bt


@router.get("/", response_model=list[BacktestResult])
def list_backtests():
    """List all backtest results"""
    return store.list_backtests()
