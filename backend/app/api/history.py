"""History API - records all strategy adjustments and backtest results"""
from fastapi import APIRouter, HTTPException, Query
from typing import Optional

from ..services.store import store
from ..models.schemas import HistoryRecord

router = APIRouter(prefix="/history", tags=["history"])


@router.get("/")
def list_history(
    limit: int = Query(100, ge=1, le=500),
    record_type: Optional[str] = Query(None, description="Filter: strategy_create, strategy_update, strategy_delete, backtest"),
):
    """List all history records (newest first)"""
    records = store.list_history(limit=limit, record_type=record_type)
    return [r.model_dump() for r in records]


@router.get("/{record_id}")
def get_history(record_id: str):
    """Get a single history record"""
    record = store.get_history(record_id)
    if not record:
        raise HTTPException(status_code=404, detail="History record not found")
    return record.model_dump()


@router.delete("/{record_id}")
def delete_history(record_id: str):
    """Delete a history record"""
    if not store.delete_history(record_id):
        raise HTTPException(status_code=404, detail="History record not found")
    return {"ok": True}


@router.delete("/")
def clear_history():
    """Clear all history records"""
    store.clear_history()
    return {"ok": True}
