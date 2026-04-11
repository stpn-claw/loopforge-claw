#!/usr/bin/env python3
"""
Test the cycle trace bundle generator for VESPERCLAW compatibility.
"""

import json
from sim.cycle_trace import (
    CycleTraceGenerator,
    trace_bundle_to_json,
    CycleMode,
    generate_example_cycle_trace,
)


def test_observe_cycle_generation() -> None:
    """Test generation of observation cycle trace."""
    print("=== Test 1: Observe cycle generation ===")
    
    generator = CycleTraceGenerator()
    bundle = generator.generate_observe_cycle(
        goal_stub="Test observation cycle",
        mode=CycleMode.OBSERVE,
    )
    
    # Verify structure
    assert bundle.cycle_id.startswith("cycle_observe_")
    assert bundle.mode == CycleMode.OBSERVE
    assert bundle.goal_stub == "Test observation cycle"
    assert bundle.observation_snapshot is not None
    assert bundle.observation_summary is not None
    assert bundle.founder_review_needed is False
    
    # Verify required fields
    assert bundle.chosen_action_stub != ""
    assert bundle.expected_outcome_stub != ""
    assert bundle.actual_outcome_stub != ""
    assert bundle.next_tension_stub != ""
    
    print(f"OK - Observe cycle generated: {bundle.cycle_id}")
    # observation_summary is a dict, not a string
    summary_str = str(bundle.observation_summary)[:50]
    print(f"    Observation summary: {summary_str}...")
    return bundle


def test_scenario_cycle_generation() -> None:
    """Test generation of scenario execution cycle trace."""
    print("\n=== Test 2: Scenario cycle generation ===")
    
    generator = CycleTraceGenerator()
    bundle = generator.generate_scenario_cycle(
        scenario_name="baseline_day_0",
        seed=123456,
        goal_stub="Test scenario execution",
        mode=CycleMode.SIMULATE,
    )
    
    assert bundle.cycle_id.startswith("cycle_simulate_")
    assert bundle.mode == CycleMode.SIMULATE
    assert bundle.scenario_name == "baseline_day_0"
    assert bundle.scenario_seed == 123456
    assert bundle.scenario_run is not None
    assert "run_id" in bundle.scenario_run
    assert "metrics" in bundle.scenario_run
    
    print(f"OK - Scenario cycle generated: {bundle.cycle_id}")
    print(f"    Scenario: {bundle.scenario_name}, Seed: {bundle.scenario_seed}")
    return bundle


def test_comparison_cycle_generation() -> None:
    """Test generation of comparison cycle trace."""
    print("\n=== Test 3: Comparison cycle generation ===")
    
    generator = CycleTraceGenerator()
    bundle = generator.generate_comparison_cycle(
        baseline_scenario="baseline_day_0",
        candidate_scenario="baseline_day_0",
        baseline_seed=111111,
        candidate_seed=222222,
        goal_stub="Test scenario comparison",
        mode=CycleMode.REVIEW,
    )
    
    assert bundle.cycle_id.startswith("cycle_review_")
    assert bundle.mode == CycleMode.REVIEW
    assert bundle.comparison_summary is not None
    assert bundle.comparison_id is not None
    assert "comparison_id" in bundle.comparison_summary
    assert "metric_deltas" in bundle.comparison_summary
    
    # Check if founder review needed based on significance
    has_high_significance = any(
        delta.get("significance") == "high"
        for delta in bundle.comparison_summary.get("metric_deltas", [])
    )
    assert bundle.founder_review_needed == has_high_significance
    
    print(f"OK - Comparison cycle generated: {bundle.cycle_id}")
    print(f"    Comparison ID: {bundle.comparison_id}")
    return bundle


def test_intervention_validation_cycle_generation() -> None:
    """Test generation of intervention validation cycle trace."""
    print("\n=== Test 4: Intervention validation cycle generation ===")
    
    generator = CycleTraceGenerator()
    
    interventions = [
        {
            "intervention_id": "test_int_001",
            "timestamp": "2026-04-11T07:49:00.000000",
            "intervention_type": "adjust_plan",
            "requested_effect": "Test plan adjustment",
            "parameters": {
                "room_id": "conveyor",
                "adjustment_type": "allocate_workers",
                "worker_count": 3,
            },
        },
        {
            "intervention_id": "test_int_002",
            "timestamp": "2026-04-11T07:49:00.000000",
            "intervention_type": "unsupported_type",
            "requested_effect": "Test unsupported intervention",
            "parameters": {},
        },
    ]
    
    bundle = generator.generate_intervention_validation_cycle(
        interventions=interventions,
        goal_stub="Test intervention validation",
        mode=CycleMode.SPECIFY,
    )
    
    assert bundle.cycle_id.startswith("cycle_specify_")
    assert bundle.mode == CycleMode.SPECIFY
    assert len(bundle.candidate_interventions) == 2
    assert len(bundle.validation_results) == 2
    
    # Check validation results
    supported_count = sum(1 for r in bundle.validation_results if r.get("supported", False))
    rejected_count = sum(1 for r in bundle.validation_results if not r.get("supported", False))
    
    assert supported_count >= 1  # At least one should be supported
    assert rejected_count >= 1   # At least one should be rejected
    
    # Check if approval needed (R2 interventions require approval)
    requires_approval = any(
        result.get("requires_approval", False)
        for result in bundle.validation_results
    )
    assert bundle.founder_review_needed == requires_approval
    
    print(f"OK - Intervention validation cycle generated: {bundle.cycle_id}")
    print(f"    Interventions: {supported_count} supported, {rejected_count} rejected")
    return bundle


def test_pause_cycle_generation() -> None:
    """Test generation of pause cycle trace."""
    print("\n=== Test 5: Pause cycle generation ===")
    
    generator = CycleTraceGenerator()
    bundle = generator.generate_pause_cycle(
        reason="Test pause reason",
        goal_stub="Test pause cycle",
    )
    
    assert bundle.cycle_id.startswith("cycle_pause_")
    assert bundle.mode == CycleMode.PAUSE
    assert bundle.founder_review_needed is True  # Pause always requires founder to resume
    assert "Test pause reason" in bundle.next_tension_stub
    
    print(f"OK - Pause cycle generated: {bundle.cycle_id}")
    print(f"    Reason: {bundle.next_tension_stub}")
    return bundle


def test_json_serialization() -> None:
    """Test JSON serialization of cycle trace bundle."""
    print("\n=== Test 6: JSON serialization ===")
    
    generator = CycleTraceGenerator()
    bundle = generator.generate_observe_cycle(
        goal_stub="Test JSON serialization",
        mode=CycleMode.OBSERVE,
    )
    
    json_str = trace_bundle_to_json(bundle)
    
    # Parse and verify JSON structure
    data = json.loads(json_str)
    
    required_keys = {
        'cycle_id', 'timestamp', 'schema_version', 'mode',
        'goal_stub', 'current_cycle_intent',
        'observation_snapshot', 'observation_summary',
        'chosen_action_stub', 'expected_outcome_stub', 'actual_outcome_stub',
        'next_tension_stub', 'founder_review_needed',
        'workspace_health', 'notes'
    }
    
    for key in required_keys:
        assert key in data, f"Missing key in cycle trace JSON: {key}"
    
    # Verify mode is string (not enum)
    assert isinstance(data['mode'], str)
    
    print("OK - JSON serialization works")
    return json_str


def test_example_cycle_trace_generation() -> None:
    """Test generation of comprehensive example cycle trace."""
    print("\n=== Test 7: Example cycle trace generation ===")
    
    bundle = generate_example_cycle_trace()
    
    # Verify comprehensive structure
    assert bundle.cycle_id.startswith("cycle_")
    assert bundle.observation_snapshot is not None
    assert len(bundle.candidate_interventions) > 0
    assert len(bundle.validation_results) > 0
    
    # Check that example includes multiple surfaces
    has_observation = bundle.observation_snapshot is not None
    has_interventions = len(bundle.candidate_interventions) > 0
    has_validations = len(bundle.validation_results) > 0
    
    assert has_observation and has_interventions and has_validations
    
    print(f"OK - Example cycle trace generated: {bundle.cycle_id}")
    print(f"    Includes: observation, {len(bundle.candidate_interventions)} interventions")
    return bundle


def test_cycle_mode_enum() -> None:
    """Test CycleMode enum values."""
    print("\n=== Test 8: CycleMode enum ===")
    
    expected_modes = {
        "observe", "specify", "implement", "inspect",
        "simulate", "review", "escalate", "pause"
    }
    
    actual_modes = {mode.value for mode in CycleMode}
    
    assert actual_modes == expected_modes
    
    print(f"OK - CycleMode enum has {len(actual_modes)} values: {sorted(actual_modes)}")
    return actual_modes


def main() -> None:
    """Run all tests."""
    print("Testing VESPERCLAW cycle trace bundle generator")
    print("=" * 50)
    
    try:
        bundle1 = test_observe_cycle_generation()
        bundle2 = test_scenario_cycle_generation()
        bundle3 = test_comparison_cycle_generation()
        bundle4 = test_intervention_validation_cycle_generation()
        bundle5 = test_pause_cycle_generation()
        json_str = test_json_serialization()
        bundle6 = test_example_cycle_trace_generation()
        modes = test_cycle_mode_enum()
        
        print("\n" + "=" * 50)
        print("ALL TESTS PASSED")
        
        # Save example cycle trace
        example_bundle = generate_example_cycle_trace()
        with open('example_cycle_trace.json', 'w', encoding='utf-8') as f:
            f.write(trace_bundle_to_json(example_bundle, indent=2))
        
        print("\nExample cycle trace saved to: example_cycle_trace.json")
        
    except AssertionError as e:
        print(f"\nFAILED: {e}")
        raise
    except Exception as e:
        print(f"\nERROR: {e}")
        raise


if __name__ == '__main__':
    main()