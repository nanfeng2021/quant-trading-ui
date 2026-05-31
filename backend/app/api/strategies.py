"""Strategy API"""
from fastapi import APIRouter, HTTPException
import uuid
from datetime import datetime

from ..models.schemas import (
    StrategyCreate, StrategyResponse, StrategyUpdate, StrategyStatus,
    HistoryRecord,
)
from ..services.store import store

router = APIRouter(prefix="/strategies", tags=["strategies"])


@router.get("/", response_model=list[StrategyResponse])
def list_strategies():
    """List all strategies"""
    return store.list_strategies()


@router.get("/{sid}", response_model=StrategyResponse)
def get_strategy(sid: str):
    """Get a single strategy"""
    s = store.get_strategy(sid)
    if not s:
        raise HTTPException(404, "Strategy not found")
    return s


@router.post("/", response_model=StrategyResponse)
def create_strategy(req: StrategyCreate):
    """Create a new strategy"""
    s = store.create_strategy(req)
    # Record history
    record = HistoryRecord(
        id=str(uuid.uuid4())[:8],
        record_type="strategy_create",
        strategy_id=s.id,
        strategy_name=s.name,
        description=f"Created strategy: {s.name}",
        params=s.params,
        pairs=s.pairs,
        stake_amount=s.stake_amount,
        created_at=datetime.now().isoformat(),
    )
    store.add_history(record)
    return s


@router.put("/{sid}", response_model=StrategyResponse)
def update_strategy(sid: str, req: StrategyUpdate):
    """Update a strategy"""
    old_s = store.get_strategy(sid)
    if not old_s:
        raise HTTPException(404, "Strategy not found")
    
    # Build description of changes
    changes = []
    update_data = req.model_dump(exclude_unset=True)
    for k, v in update_data.items():
        old_val = getattr(old_s, k, None)
        if old_val != v:
            changes.append(f"{k}: {old_val} -> {v}")
    
    s = store.update_strategy(sid, req)
    
    # Record history
    record = HistoryRecord(
        id=str(uuid.uuid4())[:8],
        record_type="strategy_update",
        strategy_id=s.id,
        strategy_name=s.name,
        description=f"Updated: {'; '.join(changes)}" if changes else "No changes",
        params=s.params,
        pairs=s.pairs,
        stake_amount=s.stake_amount,
        created_at=datetime.now().isoformat(),
    )
    store.add_history(record)
    return s


@router.delete("/{sid}")
def delete_strategy(sid: str):
    """Delete a strategy"""
    s = store.get_strategy(sid)
    if not s:
        raise HTTPException(404, "Strategy not found")
    
    # Record history before deleting
    record = HistoryRecord(
        id=str(uuid.uuid4())[:8],
        record_type="strategy_delete",
        strategy_id=s.id,
        strategy_name=s.name,
        description=f"Deleted strategy: {s.name}",
        params=s.params,
        pairs=s.pairs,
        stake_amount=s.stake_amount,
        created_at=datetime.now().isoformat(),
    )
    store.add_history(record)
    
    store.delete_strategy(sid)
    return {"message": "Deleted"}


@router.post("/{sid}/start")
def start_strategy(sid: str):
    """Start a strategy (simulated trading)"""
    s = store.get_strategy(sid)
    if not s:
        raise HTTPException(404, "Strategy not found")
    s.status = StrategyStatus.RUNNING
    store._save()
    return {"message": f"Strategy {s.name} started", "status": "running"}


@router.post("/{sid}/stop")
def stop_strategy(sid: str):
    """Stop a strategy"""
    s = store.get_strategy(sid)
    if not s:
        raise HTTPException(404, "Strategy not found")
    s.status = StrategyStatus.STOPPED
    store._save()
    return {"message": f"Strategy {s.name} stopped", "status": "stopped"}
