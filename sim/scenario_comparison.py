"""
VESPERCLAW-compatible scenario comparison for Loopforge simulation.

This module provides structured comparison of scenario runs for
regression detection and intervention validation.
"""

from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Dict, List, Any, Optional, Tuple
import json
from datetime import datetime
from enum import Enum

from .scenario import ScenarioRun
from .api import get_snapshot_summary


class ChangeDirection(Enum):
    """Direction of change in a comparison."""
    INCREASE = "increase"
    DECREASE = "decrease"
    NO_CHANGE = "no_change"
    NEW = "new"
    REMOVED = "removed"


@dataclass
class MetricDelta:
    """Delta for a single metric."""
    metric_name: str
    baseline_value: float
    candidate_value: float
    delta: float
    delta_percent: float
    direction: ChangeDirection
    significance: str  # "high", "medium", "low"


@dataclass
class SnapshotDelta:
    """High-level snapshot comparison."""
    day_index_delta: int
    money_delta: float
    workers_delta: int
    rooms_operational_delta: int
    avg_tension_delta: float
    risk_meter_delta: float
    reputation_delta: float


@dataclass
class ScenarioComparison:
    """Structured comparison of two scenario runs."""
    comparison_id: str
    timestamp: str  # ISO 8601
    schema_version: str = "1.0.0"
    baseline_run_id: str = ""
    candidate_run_id: str = ""
    shared_scenario_id: Optional[str] = None
    shared_scenario_name: Optional[str] = None
    
    # Core deltas
    metric_deltas: List[MetricDelta] = None
    snapshot_delta: Optional[SnapshotDelta] = None
    event_count_delta: int = 0
    
    # Summary
    summary: str = ""
    most_significant_changes: List[str] = None
    
    def __post_init__(self):
        if self.metric_deltas is None:
            self.metric_deltas = []
        if self.most_significant_changes is None:
            self.most_significant_changes = []


def compare_scenarios(baseline: ScenarioRun, candidate: ScenarioRun) -> ScenarioComparison:
    """
    Compare two scenario runs and return structured deltas.
    
    Args:
        baseline: Baseline scenario run
        candidate: Candidate scenario run to compare against baseline
    
    Returns:
        ScenarioComparison with structured deltas
    """
    # Generate comparison ID
    comparison_id = f"cmp_{baseline.run_id[:8]}_{candidate.run_id[:8]}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    
    # Check if runs share scenario identity
    shared_scenario_id = None
    shared_scenario_name = None
    if baseline.scenario_name == candidate.scenario_name:
        shared_scenario_name = baseline.scenario_name
    
    # Extract snapshot summaries
    baseline_summary = _extract_snapshot_summary(baseline)
    candidate_summary = _extract_snapshot_summary(candidate)
    
    # Calculate metric deltas
    metric_deltas = _calculate_metric_deltas(baseline, candidate)
    
    # Calculate snapshot delta
    snapshot_delta = _calculate_snapshot_delta(baseline_summary, candidate_summary)
    
    # Calculate event count delta
    event_count_delta = candidate.event_count - baseline.event_count
    
    # Generate summary
    summary, most_significant_changes = _generate_summary(
        metric_deltas, snapshot_delta, event_count_delta,
        baseline, candidate
    )
    
    return ScenarioComparison(
        comparison_id=comparison_id,
        timestamp=datetime.now().isoformat(),
        baseline_run_id=baseline.run_id,
        candidate_run_id=candidate.run_id,
        shared_scenario_id=shared_scenario_id,
        shared_scenario_name=shared_scenario_name,
        metric_deltas=metric_deltas,
        snapshot_delta=snapshot_delta,
        event_count_delta=event_count_delta,
        summary=summary,
        most_significant_changes=most_significant_changes,
    )


def _extract_snapshot_summary(run: ScenarioRun) -> Dict[str, Any]:
    """Extract summary data from a scenario run."""
    return {
        "day_index": run.day_index,
        "start_money": run.start_snapshot.get("money", 0.0),
        "end_money": run.end_snapshot.get("money", 0.0),
        "start_workers": run.start_snapshot.get("workers_count", 0),
        "end_workers": run.end_snapshot.get("workers_count", 0),
        "rooms_operational": _count_rooms_with_supervisor(run.end_snapshot),
        "avg_tension": _calculate_avg_tension(run.end_snapshot),
        "risk_meter": run.end_snapshot.get("risk_meter", 0.0),
        "reputation": run.end_snapshot.get("reputation", 0.0),
    }


def _count_rooms_with_supervisor(snapshot: Dict[str, Any]) -> int:
    """Count rooms with assigned supervisor."""
    rooms = snapshot.get("rooms", {})
    count = 0
    for room_data in rooms.values():
        if room_data.get("assigned_supervisor"):
            count += 1
    return count


def _calculate_avg_tension(snapshot: Dict[str, Any]) -> float:
    """Calculate average room tension."""
    rooms = snapshot.get("rooms", {})
    if not rooms:
        return 0.0
    
    total_tension = sum(room.get("tension", 0.0) for room in rooms.values())
    return total_tension / len(rooms)


def _calculate_metric_deltas(baseline: ScenarioRun, candidate: ScenarioRun) -> List[MetricDelta]:
    """Calculate deltas for key metrics."""
    deltas = []
    
    # Key metrics to compare
    metric_keys = [
        ("money_delta", "Money delta"),
        ("brains_produced", "Brains produced"),
        ("brains_sold", "Brains sold"),
        ("new_workers", "New workers"),
        ("workers_lost", "Workers lost"),
        ("chaos", "Chaos"),
    ]
    
    for metric_key, metric_name in metric_keys:
        baseline_value = baseline.metrics.get(metric_key, 0.0)
        candidate_value = candidate.metrics.get(metric_key, 0.0)
        
        delta = candidate_value - baseline_value
        
        # Calculate percentage change (handle zero baseline)
        if abs(baseline_value) > 0.001:
            delta_percent = (delta / abs(baseline_value)) * 100
        else:
            delta_percent = 100.0 if abs(delta) > 0.001 else 0.0
        
        # Determine direction
        if delta > 0.001:
            direction = ChangeDirection.INCREASE
        elif delta < -0.001:
            direction = ChangeDirection.DECREASE
        else:
            direction = ChangeDirection.NO_CHANGE
        
        # Determine significance
        significance = _determine_significance(metric_key, delta, delta_percent)
        
        deltas.append(MetricDelta(
            metric_name=metric_name,
            baseline_value=baseline_value,
            candidate_value=candidate_value,
            delta=delta,
            delta_percent=delta_percent,
            direction=direction,
            significance=significance,
        ))
    
    return deltas


def _determine_significance(metric_key: str, delta: float, delta_percent: float) -> str:
    """Determine significance level of a delta."""
    # Different thresholds for different metrics
    thresholds = {
        "money_delta": (100.0, 50.0),  # (high, medium) in absolute units
        "brains_produced": (10.0, 5.0),
        "brains_sold": (10.0, 5.0),
        "new_workers": (3, 1),
        "workers_lost": (3, 1),
        "chaos": (5.0, 2.0),
    }
    
    high_thresh, medium_thresh = thresholds.get(metric_key, (10.0, 5.0))
    
    if abs(delta) >= high_thresh or abs(delta_percent) >= 50:
        return "high"
    elif abs(delta) >= medium_thresh or abs(delta_percent) >= 20:
        return "medium"
    else:
        return "low"


def _calculate_snapshot_delta(
    baseline_summary: Dict[str, Any],
    candidate_summary: Dict[str, Any]
) -> SnapshotDelta:
    """Calculate high-level snapshot deltas."""
    return SnapshotDelta(
        day_index_delta=candidate_summary["day_index"] - baseline_summary["day_index"],
        money_delta=candidate_summary["end_money"] - baseline_summary["end_money"],
        workers_delta=candidate_summary["end_workers"] - baseline_summary["end_workers"],
        rooms_operational_delta=candidate_summary["rooms_operational"] - baseline_summary["rooms_operational"],
        avg_tension_delta=candidate_summary["avg_tension"] - baseline_summary["avg_tension"],
        risk_meter_delta=candidate_summary["risk_meter"] - baseline_summary["risk_meter"],
        reputation_delta=candidate_summary["reputation"] - baseline_summary["reputation"],
    )


def _generate_summary(
    metric_deltas: List[MetricDelta],
    snapshot_delta: SnapshotDelta,
    event_count_delta: int,
    baseline: ScenarioRun,
    candidate: ScenarioRun,
) -> Tuple[str, List[str]]:
    """Generate textual summary and list of most significant changes."""
    most_significant = []
    
    # Find high-significance metric changes
    high_changes = [d for d in metric_deltas if d.significance == "high"]
    for change in high_changes[:3]:  # Limit to top 3
        direction_str = "increased" if change.direction == ChangeDirection.INCREASE else "decreased"
        most_significant.append(
            f"{change.metric_name} {direction_str} by {abs(change.delta):.1f} "
            f"({abs(change.delta_percent):.1f}%)"
        )
    
    # Add snapshot changes if significant
    if abs(snapshot_delta.money_delta) > 100:
        direction = "increased" if snapshot_delta.money_delta > 0 else "decreased"
        most_significant.append(
            f"Final money {direction} by ${abs(snapshot_delta.money_delta):.1f}"
        )
    
    if abs(snapshot_delta.workers_delta) > 2:
        direction = "increased" if snapshot_delta.workers_delta > 0 else "decreased"
        most_significant.append(
            f"Worker count {direction} by {abs(snapshot_delta.workers_delta)}"
        )
    
    # Add event count change if significant
    if abs(event_count_delta) > 3:
        direction = "more" if event_count_delta > 0 else "fewer"
        most_significant.append(
            f"{abs(event_count_delta)} {direction} events occurred"
        )
    
    # Generate overall summary
    if not most_significant:
        summary = "No significant changes detected between runs."
    else:
        change_count = len(most_significant)
        summary = f"Found {change_count} significant change(s): " + "; ".join(most_significant[:3])
    
    return summary, most_significant


def comparison_to_json(comparison: ScenarioComparison, indent: int = 2) -> str:
    """
    Convert a ScenarioComparison to JSON string.
    
    Args:
        comparison: ScenarioComparison object
        indent: JSON indentation level
    
    Returns:
        JSON string representation
    """
    # Convert nested objects to dicts
    data = asdict(comparison)
    
    # Convert enums to strings
    for metric_delta in data["metric_deltas"]:
        metric_delta["direction"] = metric_delta["direction"].value
    
    return json.dumps(data, indent=indent)


def compare_runs_from_json(
    baseline_json: str,
    candidate_json: str,
) -> ScenarioComparison:
    """
    Compare two scenario runs from JSON strings.
    
    Args:
        baseline_json: JSON string of baseline scenario run
        candidate_json: JSON string of candidate scenario run
    
    Returns:
        ScenarioComparison with structured deltas
    """
    from .scenario import scenario_from_json
    
    baseline = scenario_from_json(baseline_json)
    candidate = scenario_from_json(candidate_json)
    
    return compare_scenarios(baseline, candidate)