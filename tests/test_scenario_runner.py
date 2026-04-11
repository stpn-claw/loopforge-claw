#!/usr/bin/env python3
"""
Test the scenario runner for VESPERCLAW compatibility.
"""

import json
from sim.scenario import (
    run_default_scenario,
    scenario_run_to_json,
    get_run_summary,
    create_basic_plan,
    ScenarioInputs,
)
from sim.specs import build_default_spec
from sim.state import default_state
from sim.policy import default_policies


def test_scenario_basic() -> None:
    """Test basic scenario execution."""
    print("=== Test 1: Basic scenario execution ===")
    
    run = run_default_scenario(
        scenario_name="test_basic",
        seed=12345,
        day_index=0,
    )
    
    # Verify required fields
    assert hasattr(run, 'run_id')
    assert hasattr(run, 'timestamp')
    assert run.schema_version == "1.0.0"
    assert run.scenario_name == "test_basic"
    assert run.seed == 12345
    assert run.day_index == 0
    assert run.event_count >= 0
    
    # Verify snapshots are embedded
    assert 'snapshot_id' in run.start_snapshot
    assert 'snapshot_id' in run.end_snapshot
    assert 'rooms' in run.start_snapshot
    assert 'rooms' in run.end_snapshot
    
    # Verify metrics
    assert 'money_delta' in run.metrics
    assert 'brains_produced' in run.metrics
    assert 'chaos' in run.metrics
    
    print("OK - Basic scenario execution passed")
    return run


def test_scenario_json() -> None:
    """Test JSON serialization of scenario run."""
    print("\n=== Test 2: Scenario JSON serialization ===")
    
    run = run_default_scenario(scenario_name="test_json", seed=999)
    json_str = scenario_run_to_json(run)
    
    # Parse and verify JSON structure
    data = json.loads(json_str)
    
    required_keys = {
        'run_id', 'timestamp', 'schema_version', 'scenario_name', 'seed',
        'day_index', 'plan_summary', 'policy_name', 'start_snapshot',
        'end_snapshot', 'metrics', 'event_count', 'event_summary'
    }
    
    for key in required_keys:
        assert key in data, f"Missing key in scenario JSON: {key}"
    
    # Verify nested structures
    assert 'production_plan' in data['plan_summary']
    assert 'money_delta' in data['metrics']
    assert isinstance(data['event_summary'], list)
    
    print("OK - JSON serialization passed")
    return json_str


def test_scenario_summary() -> None:
    """Test scenario run summary generation."""
    print("\n=== Test 3: Scenario summary ===")
    
    run = run_default_scenario(scenario_name="test_summary", seed=777)
    summary = get_run_summary(run)
    
    # Verify summary fields
    required_keys = {
        'run_id', 'scenario', 'seed', 'day', 'policy',
        'duration_ms', 'event_count', 'money_delta',
        'workers_delta', 'brains_produced', 'chaos',
        'start_money', 'end_money', 'start_workers', 'end_workers'
    }
    
    for key in required_keys:
        assert key in summary, f"Missing key in summary: {key}"
    
    print("OK - Summary generation passed")
    print(f"  Summary: {json.dumps(summary, indent=2)[:200]}...")
    return summary


def test_custom_inputs() -> None:
    """Test scenario with custom inputs."""
    print("\n=== Test 4: Custom scenario inputs ===")
    
    spec = build_default_spec()
    initial_state = default_state(spec, day_index=3)
    plan = create_basic_plan(day_index=3)
    policies = default_policies()
    policy = policies[1] if len(policies) > 1 else policies[0]
    
    from sim.scenario import ScenarioInputs, run_scenario
    
    inputs = ScenarioInputs(
        scenario_name="custom_test",
        seed=55555,
        day_index=3,
        plan=plan,
        policy=policy,
        spec=spec,
        initial_state=initial_state,
    )
    
    run = run_scenario(inputs)
    
    assert run.scenario_name == "custom_test"
    assert run.seed == 55555
    assert run.day_index == 3
    assert run.policy_name == policy.name
    
    print("OK - Custom inputs passed")
    return run


def main() -> None:
    """Run all tests."""
    print("Testing VESPERCLAW scenario runner")
    print("=" * 50)
    
    try:
        run = test_scenario_basic()
        json_str = test_scenario_json()
        summary = test_scenario_summary()
        custom_run = test_custom_inputs()
        
        print("\n" + "=" * 50)
        print("ALL TESTS PASSED")
        
        # Save example scenario run
        example_run = run_default_scenario(
            scenario_name="example_scenario",
            seed=424242,
            day_index=0,
        )
        
        with open('example_scenario_run.json', 'w', encoding='utf-8') as f:
            f.write(scenario_run_to_json(example_run, indent=2))
        
        print("\nExample scenario run saved to: example_scenario_run.json")
        
    except AssertionError as e:
        print(f"\nFAILED: {e}")
        raise
    except Exception as e:
        print(f"\nERROR: {e}")
        raise


if __name__ == '__main__':
    main()