"""
VESPERCLAW-compatible snapshot API for Loopforge simulation.

This module provides read-only observation surfaces that return
structured, machine-readable snapshots of the simulation state.
"""

from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Dict, List, Any
import json
from datetime import datetime

from .specs import GameSpec
from .state import GameState
from .engine import DayResult


@dataclass
class RoomSnapshot:
    """Snapshot of a single room's operational state."""
    room_id: str
    assigned_supervisor: str | None
    assigned_workers: int
    tension: float
    brains_multiplier: float
    accident_multiplier: float
    accident_chance_add: float
    quality_add: float
    capacity: float  # from spec
    throughput: float  # from spec
    risk: float  # from spec
    quality_base: float  # from spec


@dataclass
class WorkerStatsSnapshot:
    """Snapshot of worker population statistics."""
    smartness: float
    ambition: float
    obedience: float
    fatigue: float
    morale: float


@dataclass
class WorldSnapshot:
    """Canonical snapshot of world state for VESPERCLAW observation."""
    snapshot_id: str
    timestamp: str  # ISO 8601
    day_index: int
    money: float
    workers_count: int
    worker_stats: WorkerStatsSnapshot
    rooms: Dict[str, RoomSnapshot]
    risk_meter: float
    reputation: float
    schema_version: str = "1.0.0"
    event_count: int = 0  # from DayResult if available
    chaos_total: float = 0.0  # from DayResult if available


def get_snapshot(
    spec: GameSpec,
    state: GameState,
    day_result: DayResult | None = None,
    snapshot_id: str | None = None,
) -> WorldSnapshot:
    """
    Return a structured, machine-readable snapshot of the simulation state.
    
    Args:
        spec: Game specification
        state: Current game state
        day_result: Optional day result for event/chaos data
        snapshot_id: Optional custom ID, defaults to timestamp-based
    
    Returns:
        WorldSnapshot object with canonical observation data
    """
    if snapshot_id is None:
        snapshot_id = f"snapshot_{state.day_index:04d}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    
    # Build room snapshots
    rooms: Dict[str, RoomSnapshot] = {}
    for room_id, room_state in state.rooms.items():
        room_spec = spec.rooms[room_id]
        rooms[room_id] = RoomSnapshot(
            room_id=room_id,
            assigned_supervisor=room_state.assigned_supervisor,
            assigned_workers=room_state.assigned_workers,
            tension=room_state.tension,
            brains_multiplier=room_state.brains_multiplier,
            accident_multiplier=room_state.accident_multiplier,
            accident_chance_add=room_state.accident_chance_add,
            quality_add=room_state.quality_add,
            capacity=room_spec.capacity,
            throughput=room_spec.throughput,
            risk=room_spec.risk,
            quality_base=room_spec.quality_base,
        )
    
    # Worker stats
    worker_stats = WorkerStatsSnapshot(
        smartness=state.worker_stats.smartness,
        ambition=state.worker_stats.ambition,
        obedience=state.worker_stats.obedience,
        fatigue=state.worker_stats.fatigue,
        morale=state.worker_stats.morale,
    )
    
    # Event/chaos data from day result if available
    event_count = 0
    chaos_total = 0.0
    if day_result is not None:
        event_count = len(day_result.event_log)
        chaos_total = day_result.ledger.chaos
    
    return WorldSnapshot(
        snapshot_id=snapshot_id,
        timestamp=datetime.now().isoformat(),
        day_index=state.day_index,
        money=state.money,
        workers_count=state.workers_count,
        worker_stats=worker_stats,
        rooms=rooms,
        risk_meter=state.risk_meter,
        reputation=state.reputation,
        event_count=event_count,
        chaos_total=chaos_total,
    )


def snapshot_to_json(snapshot: WorldSnapshot, indent: int = 2) -> str:
    """
    Convert a WorldSnapshot to JSON string.
    
    Args:
        snapshot: WorldSnapshot object
        indent: JSON indentation level
    
    Returns:
        JSON string representation
    """
    return json.dumps(asdict(snapshot), indent=indent)


def snapshot_from_json(json_str: str) -> WorldSnapshot:
    """
    Reconstruct a WorldSnapshot from JSON string.
    
    Args:
        json_str: JSON string representation
    
    Returns:
        WorldSnapshot object
    """
    data = json.loads(json_str)
    
    # Reconstruct nested objects
    worker_stats_data = data.pop("worker_stats")
    worker_stats = WorkerStatsSnapshot(**worker_stats_data)
    
    rooms_data = data.pop("rooms")
    rooms = {}
    for room_id, room_data in rooms_data.items():
        rooms[room_id] = RoomSnapshot(**room_data)
    
    return WorldSnapshot(
        worker_stats=worker_stats,
        rooms=rooms,
        **data
    )


def get_snapshot_summary(snapshot: WorldSnapshot) -> Dict[str, Any]:
    """
    Return a high-level summary of the snapshot for quick inspection.
    
    Args:
        snapshot: WorldSnapshot object
    
    Returns:
        Dictionary with summary metrics
    """
    total_workers_assigned = sum(room.assigned_workers for room in snapshot.rooms.values())
    avg_tension = sum(room.tension for room in snapshot.rooms.values()) / max(1, len(snapshot.rooms))
    rooms_with_supervisor = sum(1 for room in snapshot.rooms.values() if room.assigned_supervisor)
    
    return {
        "day": snapshot.day_index,
        "money": snapshot.money,
        "total_workers": snapshot.workers_count,
        "workers_assigned": total_workers_assigned,
        "rooms_operational": rooms_with_supervisor,
        "avg_tension": round(avg_tension, 2),
        "risk_meter": snapshot.risk_meter,
        "reputation": snapshot.reputation,
        "event_count": snapshot.event_count,
        "chaos_total": round(snapshot.chaos_total, 2),
    }