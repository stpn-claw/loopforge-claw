"""
Tests for reflection integration orchestrator (Patch D).
Verifies episode closure stitching works end-to-end.
"""

import sys
import os
import tempfile
from pathlib import Path

# Add sim to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from sim.reflection_integration import run_episode_closure
from sim.episode_slice import EpisodeSliceResult
from sim.scenario import ScenarioRun
from sim.scenario_comparison import ScenarioComparison, MetricDelta, ChangeDirection
from sim.persistence import BeliefRegistry
from sim.belief_update import BeliefUpdateHook


def _make_scenario_run(scenario_name: str, output_value: float, worker_loss_rate: float, chaos_level: float) -> ScenarioRun:
    """Helper to create mock scenario runs."""
    return ScenarioRun(
        run_id=f"run_{scenario_name}",
        timestamp="2026-04-13T10:00:00Z",
        scenario_name=scenario_name,
        seed=42,
        day_index=0,
        plan_summary={"workers_allocated": 10},
        policy_name="default",
        start_snapshot={"population": 100},
        end_snapshot={
            "population": 100,
            "output_value": output_value,
            "worker_loss_rate": worker_loss_rate,
            "chaos_level": chaos_level
        },
        metrics={
            "output_value": output_value,
            "worker_loss_rate": worker_loss_rate,
            "chaos_level": chaos_level
        },
        event_count=5,
        event_summary=[]
    )


def make_metric(name: str, baseline: float, candidate: float) -> MetricDelta:
    """Helper to create MetricDelta objects."""
    delta = candidate - baseline
    delta_percent = ((candidate - baseline) / baseline * 100) if baseline != 0 else 0
    direction = ChangeDirection.INCREASE if candidate > baseline else ChangeDirection.DECREASE
    significance = "high" if abs(delta_percent) > 10 else ("medium" if abs(delta_percent) > 1 else "low")
    
    return MetricDelta(
        metric_name=name,
        baseline_value=baseline,
        candidate_value=candidate,
        delta=delta,
        delta_percent=delta_percent,
        direction=direction,
        significance=significance
    )


def make_comparison(base_id: str, candidate_id: str, metrics) -> ScenarioComparison:
    """Helper to create ScenarioComparison objects."""
    return ScenarioComparison(
        comparison_id=base_id,
        timestamp="2026-04-13T16:00:00Z",
        baseline_run_id="run_baseline",
        candidate_run_id="run_candidate",
        shared_scenario_name="baseline_day_0",
        metric_deltas=metrics
    )


def test_episode_closure_with_significant_changes():
    """Test closure when comparison has significant changes."""
    # Create belief registry and hook
    registry = BeliefRegistry()
    hook = BeliefUpdateHook(registry)
    
    # Create mock episode result with high-significance comparison
    baseline_run = _make_scenario_run("baseline_day_0", 100.0, 0.05, 0.3)
    intervention_run = _make_scenario_run("baseline_day_0", 110.0, 0.05, 0.25)
    
    comparison = make_comparison("cmp_test_001", "cmp_test_001", [
        make_metric("output_value", 100.0, 110.0),
        make_metric("chaos_level", 0.3, 0.25)
    ])
    
    episode_result = EpisodeSliceResult(
        episode_id="test-episode-001",
        scenario_name="baseline_day_0",
        timestamp="2026-04-13T16:00:00Z",
        baseline_run=baseline_run,
        intervention_run=intervention_run,
        comparison=comparison
    )
    
    # Run closure
    with tempfile.TemporaryDirectory() as tmpdir:
        result = run_episode_closure(episode_result, hook, memory_dir=tmpdir)
        
        # Verify outputs
        assert result["episode_id"] == "test-episode-001"
        assert result["scenario_name"] == "baseline_day_0"
        assert result["belief_outcome"] in ["updated", "created"], f"Expected 'updated' or 'created', got '{result['belief_outcome']}'"
        assert result["updates_applied"] + result["beliefs_created"] > 0, "Expected at least one belief operation"
        assert result["no_update_reason"] is None, f"Expected no reason but got: {result['no_update_reason']}"
        assert result["packet_path"].endswith("test-episode-001.md"), f"Packet path should end with episode id: {result['packet_path']}"
        assert os.path.exists(result["packet_path"]), f"Packet file should exist: {result['packet_path']}"
        
        print("[PASS] test_episode_closure_with_significant_changes PASSED")


def test_episode_closure_with_low_signal_changes():
    """Test closure when comparison has no significant changes."""
    # Create belief registry and hook
    registry = BeliefRegistry()
    hook = BeliefUpdateHook(registry)
    
    # Create mock episode result with low-significance comparison
    baseline_run = _make_scenario_run("baseline_day_0", 100.0, 0.05, 0.3)
    intervention_run = _make_scenario_run("baseline_day_0", 100.5, 0.05, 0.29)
    
    comparison = make_comparison("cmp_test_002", "cmp_test_002", [
        make_metric("output_value", 100.0, 100.5)
    ])
    
    episode_result = EpisodeSliceResult(
        episode_id="test-episode-002",
        scenario_name="baseline_day_0",
        timestamp="2026-04-13T16:00:00Z",
        baseline_run=baseline_run,
        intervention_run=intervention_run,
        comparison=comparison
    )
    
    # Run closure
    with tempfile.TemporaryDirectory() as tmpdir:
        result = run_episode_closure(episode_result, hook, memory_dir=tmpdir)
        
        # Verify outputs - should return no-update due to low signal
        assert result["episode_id"] == "test-episode-002"
        assert result["belief_outcome"] == "no-update", f"Expected 'no-update' due to low signal, got: {result['belief_outcome']}"
        assert result["no_update_reason"] is not None, "Expected a reason for no update"
        assert result["packet_path"].endswith("test-episode-002.md")
        assert os.path.exists(result["packet_path"])
        
        print("[PASS] test_episode_closure_with_low_signal_changes PASSED")


def test_episode_closure_with_missing_comparison():
    """Test closure when no comparison is available."""
    # Create belief registry and hook
    registry = BeliefRegistry()
    hook = BeliefUpdateHook(registry)
    
    # Create episode result WITHOUT comparison
    baseline_run = _make_scenario_run("baseline_day_0", 100.0, 0.05, 0.3)
    intervention_run = _make_scenario_run("baseline_day_0", 100.0, 0.05, 0.3)
    
    episode_result = EpisodeSliceResult(
        episode_id="test-episode-003",
        scenario_name="baseline_day_0",
        timestamp="2026-04-13T16:00:00Z",
        baseline_run=baseline_run,
        intervention_run=intervention_run,
        comparison=None
    )
    
    # Run closure
    with tempfile.TemporaryDirectory() as tmpdir:
        result = run_episode_closure(episode_result, hook, memory_dir=tmpdir)
        
        # Verify outputs
        assert result["episode_id"] == "test-episode-003"
        assert result["belief_outcome"] == "no-update"
        assert "No comparison" in result["no_update_reason"]
        assert result["packet_path"].endswith("test-episode-003.md")
        assert os.path.exists(result["packet_path"])
        
        print("[PASS] test_episode_closure_with_missing_comparison PASSED")


def test_episode_closure_artifact_format():
    """Test that artifact markdown is readable and contains expected sections."""
    # Create belief registry and hook
    registry = BeliefRegistry()
    hook = BeliefUpdateHook(registry)
    
    # Create episode result with significant changes
    baseline_run = _make_scenario_run("baseline_day_0", 100.0, 0.05, 0.3)
    intervention_run = _make_scenario_run("baseline_day_0", 120.0, 0.04, 0.2)
    
    comparison = make_comparison("cmp_test_004", "cmp_test_004", [
        make_metric("output_value", 100.0, 120.0)
    ])
    
    episode_result = EpisodeSliceResult(
        episode_id="test-episode-004",
        scenario_name="baseline_day_0",
        timestamp="2026-04-13T16:00:00Z",
        baseline_run=baseline_run,
        intervention_run=intervention_run,
        comparison=comparison
    )
    
    # Run closure
    with tempfile.TemporaryDirectory() as tmpdir:
        result = run_episode_closure(episode_result, hook, memory_dir=tmpdir)
        
        # Read artifact and check format
        with open(result["packet_path"], "r", encoding="utf-8") as f:
            content = f.read()
        
        # Check for key sections
        assert "# Episode:" in content
        assert "## Comparison" in content or "Execution Results" in content
        assert "## Belief Updates" in content
        assert "output_value" in content
        
        print("[PASS] test_episode_closure_artifact_format PASSED")


if __name__ == "__main__":
    test_episode_closure_with_significant_changes()
    test_episode_closure_with_low_signal_changes()
    test_episode_closure_with_missing_comparison()
    test_episode_closure_artifact_format()
    print("\n=== ALL TESTS PASSED ===")
