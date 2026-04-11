#!/usr/bin/env python3
"""
Test the scenario comparison for VESPERCLAW compatibility.
"""

import json
from sim.scenario_registry import execute_scenario
from sim.scenario_comparison import (
    compare_scenarios,
    compare_runs_from_json,
    comparison_to_json,
    ScenarioComparison,
    ChangeDirection,
)


def test_comparison_basic() -> None:
    """Test basic scenario comparison."""
    print("=== Test 1: Basic scenario comparison ===")
    
    # Execute two scenarios with same seed (should be similar)
    run1 = execute_scenario("baseline_day_0", override_seed=111111)
    run2 = execute_scenario("baseline_day_0", override_seed=111111)
    
    comparison = compare_scenarios(run1, run2)
    
    # Verify comparison structure
    assert comparison.baseline_run_id == run1.run_id
    assert comparison.candidate_run_id == run2.run_id
    assert comparison.shared_scenario_name == "Baseline Day 0"
    assert len(comparison.metric_deltas) > 0
    assert comparison.snapshot_delta is not None
    assert comparison.summary != ""
    
    print(f"OK - Comparison created: {comparison.comparison_id}")
    print(f"    Summary: {comparison.summary[:100]}...")
    return comparison


def test_comparison_different_seeds() -> None:
    """Test comparison of same scenario with different seeds."""
    print("\n=== Test 2: Comparison with different seeds ===")
    
    run1 = execute_scenario("baseline_day_0", override_seed=222222)
    run2 = execute_scenario("baseline_day_0", override_seed=333333)
    
    comparison = compare_scenarios(run1, run2)
    
    # Should have deltas (different seeds produce different results)
    assert any(d.delta != 0 for d in comparison.metric_deltas)
    
    # Check metric deltas structure
    for delta in comparison.metric_deltas:
        assert delta.metric_name != ""
        assert delta.direction in [ChangeDirection.INCREASE, ChangeDirection.DECREASE, ChangeDirection.NO_CHANGE]
        assert delta.significance in ["high", "medium", "low"]
    
    print(f"OK - Found {len(comparison.most_significant_changes)} significant changes")
    return comparison


def test_comparison_json() -> None:
    """Test JSON serialization of comparison."""
    print("\n=== Test 3: Comparison JSON serialization ===")
    
    run1 = execute_scenario("production_day_3", override_seed=444444)
    run2 = execute_scenario("production_day_3", override_seed=555555)
    
    comparison = compare_scenarios(run1, run2)
    json_str = comparison_to_json(comparison)
    
    # Parse and verify JSON structure
    data = json.loads(json_str)
    
    required_keys = {
        'comparison_id', 'timestamp', 'schema_version',
        'baseline_run_id', 'candidate_run_id',
        'metric_deltas', 'snapshot_delta', 'event_count_delta',
        'summary', 'most_significant_changes'
    }
    
    for key in required_keys:
        assert key in data, f"Missing key in comparison JSON: {key}"
    
    # Verify metric deltas are properly serialized
    assert len(data['metric_deltas']) > 0
    assert 'direction' in data['metric_deltas'][0]
    assert 'significance' in data['metric_deltas'][0]
    
    print("OK - JSON serialization works")
    return json_str


def test_comparison_from_json() -> None:
    """Test comparison from JSON strings."""
    print("\n=== Test 4: Comparison from JSON ===")
    
    from sim.scenario import scenario_run_to_json
    
    # Create runs and convert to JSON
    run1 = execute_scenario("quality_day_2", override_seed=666666)
    run2 = execute_scenario("quality_day_2", override_seed=777777)
    
    run1_json = scenario_run_to_json(run1)
    run2_json = scenario_run_to_json(run2)
    
    # Compare from JSON
    comparison = compare_runs_from_json(run1_json, run2_json)
    
    assert comparison.baseline_run_id == run1.run_id
    assert comparison.candidate_run_id == run2.run_id
    assert comparison.shared_scenario_name == "Quality Focus Day 2"
    
    print("OK - Comparison from JSON works")
    return comparison


def test_comparison_different_scenarios() -> None:
    """Test comparison of different scenarios."""
    print("\n=== Test 5: Comparison of different scenarios ===")
    
    run1 = execute_scenario("baseline_day_0", override_seed=888888)
    run2 = execute_scenario("production_day_3", override_seed=888888)
    
    comparison = compare_scenarios(run1, run2)
    
    # Should not share scenario name (different scenarios)
    assert comparison.shared_scenario_name is None
    assert comparison.shared_scenario_id is None
    
    # Should still produce comparison
    assert len(comparison.metric_deltas) > 0
    assert comparison.snapshot_delta is not None
    
    print(f"OK - Different scenarios compared: {run1.scenario_name} vs {run2.scenario_name}")
    return comparison


def test_comparison_significance() -> None:
    """Test significance detection in comparisons."""
    print("\n=== Test 6: Significance detection ===")
    
    run1 = execute_scenario("worker_growth_day_5", override_seed=999999)
    run2 = execute_scenario("worker_growth_day_5", override_seed=000000)
    
    comparison = compare_scenarios(run1, run2)
    
    # Check that significance levels are assigned
    significance_counts = {"high": 0, "medium": 0, "low": 0}
    for delta in comparison.metric_deltas:
        significance_counts[delta.significance] += 1
    
    print(f"OK - Significance distribution: {significance_counts}")
    return comparison


def main() -> None:
    """Run all tests."""
    print("Testing VESPERCLAW scenario comparison")
    print("=" * 50)
    
    try:
        comp1 = test_comparison_basic()
        comp2 = test_comparison_different_seeds()
        json_str = test_comparison_json()
        comp3 = test_comparison_from_json()
        comp4 = test_comparison_different_scenarios()
        comp5 = test_comparison_significance()
        
        print("\n" + "=" * 50)
        print("ALL TESTS PASSED")
        
        # Save example comparison
        run_a = execute_scenario("baseline_day_0", override_seed=123123)
        run_b = execute_scenario("baseline_day_0", override_seed=456456)
        example_comparison = compare_scenarios(run_a, run_b)
        
        with open('example_comparison.json', 'w', encoding='utf-8') as f:
            f.write(comparison_to_json(example_comparison, indent=2))
        
        print("\nExample comparison saved to: example_comparison.json")
        
    except AssertionError as e:
        print(f"\nFAILED: {e}")
        raise
    except Exception as e:
        print(f"\nERROR: {e}")
        raise


if __name__ == '__main__':
    main()