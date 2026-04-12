"""
Helper functions for intervention creation and execution.
"""

from typing import Dict, Any


def create_plan_adjustment_intervention(
    room_id: str,
    worker_count: int,
    rationale: str = "",
) -> Dict[str, Any]:
    """
    Create a plan adjustment intervention for room worker allocation.
    
    Args:
        room_id: Room identifier (e.g., "security", "conveyor")
        worker_count: New worker count for the room
        rationale: Optional explanation for the adjustment
    
    Returns:
        Intervention dictionary ready for validation
    """
    return {
        "intervention_id": f"plan_adjustment_{room_id}_{worker_count}",
        "intervention_type": "plan_adjustment",
        "timestamp": "",  # Will be filled by validation
        "parameters": {
            "room_id": room_id,
            "adjustment_type": "allocate_workers",
            "worker_count": worker_count,
        },
        "requested_effect": rationale or f"Adjust {room_id} room to {worker_count} workers",
    }