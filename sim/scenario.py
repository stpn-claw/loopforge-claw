"""
VESPERCLAW-compatible scenario runner for Loopforge simulation.

This module provides repeatable scenario execution with structured outputs
for observation and evaluation.
"""

from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Dict, List, Any, Optional
import json
from datetime import datetime
import uuid

from .specs import GameSpec, build_default_spec
from .state import GameState, default_state, DayPlan
from .engine import simulate_day, DayResult
from .policy import Policy, default_policies
from .api import get_snapshot, snapshot_to_json, get_snapshot_summary


@dataclass
class ScenarioRun:
    """Structured output of a scenario execution."""
    run_id: str
    timestamp: str  # ISO 8601
    scenario_name: str
    seed: int
    day_index: int
    plan_summary: Dict[str, Any]
    policy_name: str
    start_snapshot: Dict[str, Any]  # Embedded snapshot
    end_snapshot: Dict[str, Any]  # Embedded snapshot
    metrics: Dict[str, Any]
    event_count: int
    event_summary: List[Dict[str, Any]]
    schema_version: str = "1.0.0"
    duration_ms: Optional[int] = None


@dataclass
class ScenarioInputs:
    """Input configuration for a scenario run."""
    scenario_name: str
    seed: int
    day_index: int
    plan: DayPlan
    policy: Policy
    spec: Optional[GameSpec] = None
    initial_state: Optional[GameState] = None


def run_scenario(inputs: ScenarioInputs) -> ScenarioRun:
    """
    Execute a single scenario and return structured run output.
    
    Args:
        inputs: Scenario configuration
    
    Returns:
        ScenarioRun with embedded snapshots and metrics
    """
    start_time = datetime.now()
    
    # Use provided spec/state or create defaults
    spec = inputs.spec or build_default_spec()
    initial_state = inputs.initial_state or default_state(spec, inputs.day_index)
    
    # Create start snapshot
    start_snapshot = get_snapshot(spec, initial_state)
    start_snapshot_dict = json.loads(snapshot_to_json(start_snapshot))
    
    # Run simulation
    day_result = simulate_day(
        spec=spec,
        initial_state=initial_state,
        plan=inputs.plan,
        policy=inputs.policy,
        seed=inputs.seed,
    )
    
    # Create end snapshot
    end_snapshot = get_snapshot(spec, day_result.end_state, day_result)
    end_snapshot_dict = json.loads(snapshot_to_json(end_snapshot))
    
    # Calculate duration
    end_time = datetime.now()
    duration_ms = int((end_time - start_time).total_seconds() * 1000)
    
    # Extract event summary
    event_summary = []
    for event in day_result.event_log[:10]:  # Limit to first 10 events for summary
        event_summary.append({
            "beat": event.beat,
            "scope": event.scope,
            "event_id": event.event_id,
            "choice_id": event.choice_id,
            "rooms": list(event.rooms),
            "notes": event.notes,
        })
    
    # Create plan summary
    plan_summary = {
        "production_plan": inputs.plan.production_plan,
        "supervisors_assigned": len([v for v in inputs.plan.supervisor_assignment.values() if v]),
        "total_workers_allocated": sum(inputs.plan.workers_allocated.values()),
        "rooms_with_workers": len([v for v in inputs.plan.workers_allocated.values() if v > 0]),
    }
    
    # Calculate metrics
    ledger = day_result.ledger
    metrics = {
        "money_delta": ledger.money_delta,
        "brains_produced": ledger.brains_produced,
        "brains_sold": ledger.brains_sold,
        "new_workers": ledger.new_workers,
        "workers_lost": ledger.workers_lost,
        "chaos": ledger.chaos,
        "worker_stat_deltas": ledger.worker_stat_deltas,
    }
    
    # Generate run ID
    run_id = f"run_{inputs.scenario_name}_{inputs.seed:06d}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    
    return ScenarioRun(
        run_id=run_id,
        timestamp=datetime.now().isoformat(),
        scenario_name=inputs.scenario_name,
        seed=inputs.seed,
        day_index=inputs.day_index,
        plan_summary=plan_summary,
        policy_name=inputs.policy.name,
        start_snapshot=start_snapshot_dict,
        end_snapshot=end_snapshot_dict,
        metrics=metrics,
        event_count=len(day_result.event_log),
        event_summary=event_summary,
        duration_ms=duration_ms,
    )


def scenario_run_to_json(run: ScenarioRun, indent: int = 2) -> str:
    """
    Convert a ScenarioRun to JSON string.
    
    Args:
        run: ScenarioRun object
        indent: JSON indentation level
    
    Returns:
        JSON string representation
    """
    return json.dumps(asdict(run), indent=indent)


def create_basic_plan(day_index: int = 0) -> DayPlan:
    """
    Create a basic day plan for testing scenarios.
    
    Args:
        day_index: Day index for plan constraints
    
    Returns:
        Simple DayPlan for testing
    """
    # Simple plan: assign supervisors to first 3 rooms, allocate workers evenly
    rooms = ["security", "conveyor", "burnin_theatre"]
    supervisors = ["LIMEN", "STILETTO", "CATHEXIS"]
    
    supervisor_assignment = {}
    workers_allocated = {}
    
    for i, room in enumerate(rooms):
        if i < len(supervisors):
            supervisor_assignment[room] = supervisors[i]
        workers_allocated[room] = 4  # 4 workers per room
    
    production_plan = "BRAINS" if day_index >= 3 else "BRAINS"
    
    return DayPlan(
        supervisor_assignment=supervisor_assignment,
        workers_allocated=workers_allocated,
        production_plan=production_plan,
    )


def run_default_scenario(
    scenario_name: str = "default_baseline",
    seed: int = 42,
    day_index: int = 0,
) -> ScenarioRun:
    """
    Run a default scenario with sensible defaults.
    
    Args:
        scenario_name: Name of the scenario
        seed: Random seed
        day_index: Starting day index
    
    Returns:
        ScenarioRun result
    """
    spec = build_default_spec()
    initial_state = default_state(spec, day_index)
    plan = create_basic_plan(day_index)
    
    # Use first available policy
    policies = default_policies()
    policy = policies[0] if policies else None
    
    if policy is None:
        raise ValueError("No policies available")
    
    inputs = ScenarioInputs(
        scenario_name=scenario_name,
        seed=seed,
        day_index=day_index,
        plan=plan,
        policy=policy,
        spec=spec,
        initial_state=initial_state,
    )
    
    return run_scenario(inputs)


def get_run_summary(run: ScenarioRun) -> Dict[str, Any]:
    """
    Return a high-level summary of the scenario run.
    
    Args:
        run: ScenarioRun object
    
    Returns:
        Dictionary with summary metrics
    """
    # Extract summary data from embedded snapshots
    start_money = run.start_snapshot.get("money", 0.0)
    end_money = run.end_snapshot.get("money", 0.0)
    start_workers = run.start_snapshot.get("workers_count", 0)
    end_workers = run.end_snapshot.get("workers_count", 0)
    
    return {
        "run_id": run.run_id,
        "scenario": run.scenario_name,
        "seed": run.seed,
        "day": run.day_index,
        "policy": run.policy_name,
        "duration_ms": run.duration_ms,
        "event_count": run.event_count,
        "money_delta": run.metrics["money_delta"],
        "workers_delta": run.metrics["new_workers"] - run.metrics["workers_lost"],
        "brains_produced": run.metrics["brains_produced"],
        "chaos": run.metrics["chaos"],
        "start_money": start_money,
        "end_money": end_money,
        "start_workers": start_workers,
        "end_workers": end_workers,
    }


def scenario_from_json(json_str: str) -> ScenarioRun:
    """
    Reconstruct a ScenarioRun from JSON string.
    
    Args:
        json_str: JSON string representation
    
    Returns:
        ScenarioRun object
    """
    import json
    data = json.loads(json_str)
    
    return ScenarioRun(
        run_id=data["run_id"],
        timestamp=data["timestamp"],
        scenario_name=data["scenario_name"],
        seed=data["seed"],
        day_index=data["day_index"],
        plan_summary=data["plan_summary"],
        policy_name=data["policy_name"],
        start_snapshot=data["start_snapshot"],
        end_snapshot=data["end_snapshot"],
        metrics=data["metrics"],
        event_count=data["event_count"],
        event_summary=data["event_summary"],
        schema_version=data.get("schema_version", "1.0.0"),
        duration_ms=data.get("duration_ms"),
    )