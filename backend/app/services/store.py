"""Strategy and backtest data store (in-memory + JSON persistence)"""
import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

from ..core.config import DATA_DIR
from ..models.schemas import (
    StrategyCreate, StrategyResponse, StrategyUpdate, StrategyStatus,
    BacktestResult, SimulationStatus, HistoryRecord,
)


STORE_FILE = DATA_DIR / "store.json"


class Store:
    def __init__(self):
        self.strategies: Dict[str, StrategyResponse] = {}
        self.backtests: Dict[str, BacktestResult] = {}
        self.history: List[HistoryRecord] = []
        self.simulation: Optional[SimulationStatus] = None
        self._load()

    def _load(self):
        if STORE_FILE.exists():
            with open(STORE_FILE, "r") as f:
                data = json.load(f)
            for s in data.get("strategies", []):
                sid = s["id"]
                self.strategies[sid] = StrategyResponse(**s)
            for b in data.get("backtests", []):
                bid = b["strategy_id"]
                self.backtests[bid] = BacktestResult(**b)
            for h in data.get("history", []):
                self.history.append(HistoryRecord(**h))

    def _save(self):
        data = {
            "strategies": [s.model_dump() for s in self.strategies.values()],
            "backtests": [b.model_dump() for b in self.backtests.values()],
            "history": [h.model_dump() for h in self.history],
        }
        with open(STORE_FILE, "w") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

    # ---------- Strategy CRUD ----------

    def create_strategy(self, req: StrategyCreate) -> StrategyResponse:
        now = datetime.now().isoformat()
        sid = str(uuid.uuid4())[:8]
        s = StrategyResponse(
            id=sid, name=req.name, description=req.description,
            strategy_type=req.strategy_type, params=req.params,
            pairs=req.pairs, stake_amount=req.stake_amount,
            max_open_trades=req.max_open_trades,
            status=StrategyStatus.STOPPED,
            created_at=now, updated_at=now,
        )
        self.strategies[sid] = s
        self._save()
        return s

    def get_strategy(self, sid: str) -> Optional[StrategyResponse]:
        return self.strategies.get(sid)

    def list_strategies(self) -> List[StrategyResponse]:
        return list(self.strategies.values())

    def update_strategy(self, sid: str, req: StrategyUpdate) -> Optional[StrategyResponse]:
        s = self.strategies.get(sid)
        if not s:
            return None
        update_data = req.model_dump(exclude_unset=True)
        for k, v in update_data.items():
            setattr(s, k, v)
        s.updated_at = datetime.now().isoformat()
        self.strategies[sid] = s
        self._save()
        return s

    def delete_strategy(self, sid: str) -> bool:
        if sid in self.strategies:
            del self.strategies[sid]
            self.backtests.pop(sid, None)
            self._save()
            return True
        return False

    # ---------- Backtest ----------

    def save_backtest(self, result: BacktestResult):
        self.backtests[result.strategy_id] = result
        self._save()

    def get_backtest(self, sid: str) -> Optional[BacktestResult]:
        return self.backtests.get(sid)

    def list_backtests(self) -> List[BacktestResult]:
        return list(self.backtests.values())

    # ---------- Paper Trading ----------

    def set_simulation(self, sim: SimulationStatus):
        self.simulation = sim

    def get_simulation(self) -> Optional[SimulationStatus]:
        return self.simulation

    # ---------- History ----------

    def add_history(self, record: HistoryRecord):
        """Add a history record"""
        self.history.append(record)
        self._save()

    def list_history(self, limit: int = 100, record_type: Optional[str] = None) -> List[HistoryRecord]:
        """List history records, newest first"""
        records = self.history
        if record_type:
            records = [r for r in records if r.record_type == record_type]
        # Sort by created_at descending
        records.sort(key=lambda x: x.created_at, reverse=True)
        return records[:limit]

    def get_history(self, record_id: str) -> Optional[HistoryRecord]:
        """Get a single history record"""
        for r in self.history:
            if r.id == record_id:
                return r
        return None

    def delete_history(self, record_id: str) -> bool:
        """Delete a history record"""
        for i, r in enumerate(self.history):
            if r.id == record_id:
                self.history.pop(i)
                self._save()
                return True
        return False

    def clear_history(self):
        """Clear all history"""
        self.history.clear()
        self._save()

    # ---------- Dashboard ----------

    def get_overview(self):
        strategies = self.list_strategies()
        backtests = self.list_backtests()
        running = sum(1 for s in strategies if s.status == StrategyStatus.RUNNING)

        total_capital = 0
        total_pnl = 0
        all_trades = []

        for bt in backtests:
            total_capital += bt.initial_capital
            total_pnl += bt.total_profit_abs
            for t in bt.trades[-5:]:
                all_trades.append(t.model_dump())

        all_trades.sort(key=lambda x: x.get("close_date", ""), reverse=True)

        strategy_perf = []
        for bt in backtests:
            strategy_perf.append({
                "name": bt.strategy_name,
                "profit_pct": bt.total_profit_pct,
                "win_rate": bt.win_rate,
                "trades": bt.total_trades,
                "sharpe": bt.sharpe_ratio,
                "max_dd": bt.max_drawdown_pct,
            })

        total_trades_count = sum(bt.total_trades for bt in backtests)
        total_winning = sum(bt.winning_trades for bt in backtests)
        win_rate = round(total_winning / total_trades_count * 100, 1) if total_trades_count > 0 else 0

        # Paper trading status
        from .simulation import simulation
        sim = simulation.get_status()

        return {
            "total_strategies": len(strategies),
            "running_strategies": running,
            "total_backtests": len(backtests),
            "total_capital": round(total_capital, 2),
            "total_pnl": round(total_pnl, 2),
            "win_rate": win_rate,
            "recent_trades": all_trades[:10],
            "strategy_performance": strategy_perf,
            "simulation": {
                "is_running": sim.get("is_running", False),
                "pnl": sim.get("pnl", 0),
                "total_trades": sim.get("total_trades", 0),
                "total_value": sim.get("total_value", 0),
            },
        }


# Singleton
store = Store()
