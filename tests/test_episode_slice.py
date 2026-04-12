#!/usr/bin/env python3
"""
Test the minimal Episode Harness slice for Act II.
"""

import json
from sim.episode_slice import (
    run_episode_slice,
    EpisodeSliceResult,
    generate_example_episode_slice,
)
from sim.intervention_helper import create_plan_adjustment_intervention


def test_episode_slice_creation() -> None:
    """Test EpisodeSliceResult creation and structure."""
    print("=== Test 1: EpisodeSliceResult creation ===")
    
    result = EpisodeSliceResult(
        episode_id="test_episode_001",
        timestamp="2026-04-11T13:35:00.000000",
        scenario_name="test_scenario",
        baseline_valid=True,
        intervention_validated=True,
        intervention_executed=True,
        baseline_inputs_preserved=True,
    )
    
    # Verify structure
    assert result.episode_id == "test_episode_001"
    assert result.scenario_name == "test_scenario"
    assert result.baseline_valid is True
    assert result.intervention_validated is True
    assert result.intervention_executed is True
    assert result.baseline_inputs_preserved is True
    assert result.error_message is None
    
    print(f"OK - EpisodeSliceResult created: {result.episode_id}")
    return result


def test_intervention_helper() -> None:
    """Test plan adjustment intervention creation."""
    print("\n=== Test 2: Intervention helper ===")
    
    intervention = create_plan_adjustment_intervention(
        room_id="security",
        worker_count=3,
        rationale="Test adjustment",
    )
    
    assert intervention["intervention_type"] == "plan_adjustment"
    assert intervention["parameters"]["room_id"] == "security"
    assert intervention["parameters"]["worker_count"] == 3
    assert intervention["requested_effect"] == "Test adjustment"
    
    print(f"OK - Intervention created: {intervention['intervention_id']}")
    return intervention


def test_episode_slice_invalid_scenario() -> None:
    """Test episode slice with invalid scenario name."""
    print("\n=== Test 3: Invalid scenario handling ===")
    
    intervention = create_plan_adjustment_intervention(
        room_id="security",
        worker_count=3,
    )
    
    result = run_episode_slice(
        scenario_name="nonexistent_scenario",
        intervention_data=intervention,
    )
    
    # Should fail with scenario not found
    assert result.baseline_valid is False
    assert result.error_message is not None
    assert "scenario" in result.error_message.lower()
    assert result.error_type == "scenario_not_found"
    
    print(f"OK - Invalid scenario handled: {result.error_message}")
    return result


def test_episode_slice_invalid_intervention() -> None:
    """Test episode slice with invalid intervention."""
    print("\n=== Test 4: Invalid intervention handling ===")
    
    invalid_intervention = {
        "intervention_id": "invalid_test",
        "intervention_type": "unsupported_type",  # Not in allowed types
        "timestamp": "",
        "parameters": {},
        "requested_effect": "Invalid test",
    }
    
    result = run_episode_slice(
        scenario_name="baseline_day_0",
        intervention_data=invalid_intervention,
    )
    
    # Should run baseline but fail validation
    assert result.baseline_valid is True
    assert result.baseline_run is not None
    assert result.intervention_validated is False
    assert result.error_message is not None
    assert "validation" in result.error_message.lower() or "unsupported" in result.error_message.lower()
    
    print(f"OK - Invalid intervention handled: {result.error_message}")
    return result


def test_episode_slice_successful_execution() -> None:
    """Test successful episode slice execution."""
    print("\n=== Test 5: Successful execution ===")
    
    intervention = create_plan_adjustment_intervention(
        room_id="security",
        worker_count=2,  # Small adjustment
        rationale="Test successful execution",
    )
    
    result = run_episode_slice(
        scenario_name="baseline_day_0",
        intervention_data=intervention,
        approved=True,  # Patch A testing with simulated approval
    )
    
    # Should succeed
    assert result.baseline_valid is True
    assert result.baseline_run is not None
    assert result.intervention_validated is True
    assert result.intervention_executed is True
    assert result.intervention_run is not None
    assert result.comparison is not None
    assert result.baseline_inputs_preserved is True
    assert result.error_message is None
    
    # Verify comparison structure
    assert hasattr(result.comparison, "baseline_run_id")
    assert hasattr(result.comparison, "candidate_run_id")
    assert hasattr(result.comparison, "metric_deltas")
    
    print(f"OK - Episode slice executed: {result.episode_id}")
    print(f"  Baseline valid: {result.baseline_valid}")
    print(f"  Intervention validated: {result.intervention_validated}")
    print(f"  Intervention executed: {result.intervention_executed}")
    print(f"  Baseline inputs preserved: {result.baseline_inputs_preserved}")
    print(f"  Comparison metrics: {len(result.comparison.metric_deltas)}")
    
    return result


def test_baseline_integrity() -> None:
    """Test that baseline inputs remain unchanged after intervention."""
    print("\n=== Test 6: Baseline integrity verification ===")
    
    intervention = create_plan_adjustment_intervention(
        room_id="conveyor",
        worker_count=4,
        rationale="Test baseline integrity",
    )
    
    result = run_episode_slice(
        scenario_name="baseline_day_0",
        intervention_data=intervention,
        approved=True,  # Patch A testing with simulated approval
    )
    
    # Must preserve baseline integrity
    assert result.baseline_inputs_preserved is True
    
    # Verify baseline run still has original inputs
    from sim.scenario import scenario_run_to_json
    baseline_json = scenario_run_to_json(result.baseline_run)
    baseline_data = json.loads(baseline_json)
    
    # Check that plan summary exists
    assert "plan_summary" in baseline_data
    assert "total_workers_allocated" in baseline_data["plan_summary"]
    
    print("OK - Baseline inputs preserved after intervention")
    return result


def test_example_generation() -> None:
    """Test example episode slice generation."""
    print("\n=== Test 7: Example generation ===")
    
    result = generate_example_episode_slice()
    
    # Verify example structure
    assert result.episode_id.startswith("episode_slice_")
    assert result.scenario_name == "baseline_day_0"
    assert result.baseline_valid is True
    assert result.intervention_validated is True
    assert result.intervention_executed is True
    assert result.comparison is not None
    
    print(f"OK - Example generated: {result.episode_id}")
    return result


def test_json_serialization() -> None:
    """Test JSON serialization of episode slice result."""
    print("\n=== Test 8: JSON serialization ===")
    
    result = EpisodeSliceResult(
        episode_id="test_serialization_001",
        timestamp="2026-04-11T13:35:00.000000",
        scenario_name="test_scenario",
        baseline_valid=True,
        intervention_validated=True,
        intervention_executed=True,
        baseline_inputs_preserved=True,
    )
    
    # Convert to dict
    result_dict = {
        "episode_id": result.episode_id,
        "timestamp": result.timestamp,
        "scenario_name": result.scenario_name,
        "baseline_valid": result.baseline_valid,
        "intervention_validated": result.intervention_validated,
        "intervention_executed": result.intervention_executed,
        "baseline_inputs_preserved": result.baseline_inputs_preserved,
        "error_message": result.error_message,
    }
    
    # Serialize to JSON
    json_str = json.dumps(result_dict, indent=2)
    
    # Parse back
    parsed = json.loads(json_str)
    assert parsed["episode_id"] == "test_serialization_001"
    assert parsed["scenario_name"] == "test_scenario"
    assert parsed["baseline_valid"] is True
    assert parsed["baseline_inputs_preserved"] is True
    
    print("OK - JSON serialization works")
    return json_str


def main() -> None:
    """Run all tests."""
    print("Testing minimal Episode Harness slice for Act II")
    print("=" * 60)
    
    try:
        # Run tests
        result1 = test_episode_slice_creation()
        intervention1 = test_intervention_helper()
        result2 = test_episode_slice_invalid_scenario()
        result3 = test_episode_slice_invalid_intervention()
        result4 = test_episode_slice_successful_execution()
        result5 = test_baseline_integrity()
        result6 = test_example_generation()
        json_str = test_json_serialization()
        
        print("\n" + "=" * 60)
        print("ALL TESTS PASSED")
        
        # Save example artifact
        import os
        example_result = generate_example_episode_slice()
        
        # Create episodes directory if needed
        os.makedirs("episodes", exist_ok=True)
        
        # Save example
        example_dict = {
            "episode_id": example_result.episode_id,
            "timestamp": example_result.timestamp,
            "scenario_name": example_result.scenario_name,
            "baseline_valid": example_result.baseline_valid,
            "intervention_validated": example_result.intervention_validated,
            "intervention_executed": example_result.intervention_executed,
            "baseline_inputs_preserved": example_result.baseline_inputs_preserved,
            "comparison_metrics_count": len(example_result.comparison.metric_deltas) if example_result.comparison else 0,
        }
        
        with open(f"episodes/{example_result.episode_id}_example.json", "w", encoding="utf-8") as f:
            json.dump(example_dict, f, indent=2)
        
        print(f"\nExample artifact saved: episodes/{example_result.episode_id}_example.json")
        print(f"  Episode ID: {example_result.episode_id}")
        print(f"  Scenario: {example_result.scenario_name}")
        print(f"  Baseline valid: {example_result.baseline_valid}")
        print(f"  Intervention executed: {example_result.intervention_executed}")
        print(f"  Baseline inputs preserved: {example_result.baseline_inputs_preserved}")
        print(f"  Comparison metrics: {len(example_result.comparison.metric_deltas) if example_result.comparison else 0}")
        
    except AssertionError as e:
        print(f"\nFAILED: {e}")
        raise
    except Exception as e:
        print(f"\nERROR: {e}")
        raise


if __name__ == '__main__':
    main()