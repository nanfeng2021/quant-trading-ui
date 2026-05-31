"""Paper Trading Simulation API"""
from fastapi import APIRouter, Query
from pydantic import BaseModel, Field
from typing import Optional

from ..services.simulation import simulation
from ..services.store import store

router = APIRouter(prefix="/simulation", tags=["simulation"])


class SimulationStartRequest(BaseModel):
    strategy_id: str
    timeframe: str = Field("5m", description="Timeframe: 5m / 15m / 1h")
    capital: float = Field(10000.0, description="Initial paper trading capital (USDT)")


@router.get("/status")
def get_status():
    """Get current paper trading status"""
    return simulation.get_status()


@router.post("/start")
def start_simulation(req: SimulationStartRequest):
    """Start paper trading for a strategy"""
    result = simulation.start(req.strategy_id, req.timeframe, req.capital)
    return result


@router.post("/stop")
def stop_simulation():
    """Stop paper trading and close all positions"""
    return simulation.stop()


@router.post("/reset")
def reset_simulation():
    """Reset simulation completely"""
    return simulation.reset()


@router.get("/trades")
def get_trades(limit: int = Query(50, ge=1, le=200)):
    """Get recent paper trades"""
    trades = simulation.trade_history[-limit:]
    return {"trades": list(reversed(trades)), "total": len(simulation.trade_history)}


@router.get("/equity")
def get_equity_curve():
    """Get equity curve (PnL history)"""
    return {"equity": simulation.pnl_history}


@router.get("/strategies")
def list_available_strategies():
    """List strategies available for paper trading"""
    strategies = store.list_strategies()
    return {"strategies": [
        {
            "id": s.id,
            "name": s.name,
            "strategy_type": s.strategy_type,
            "pairs": s.pairs,
            "stake_amount": s.stake_amount,
            "max_open_trades": s.max_open_trades,
            "status": s.status,
        }
        for s in strategies
    ]}
