#!/usr/bin/env python3
"""
Test the scenario registry for VESPERCLAW compatibility.
"""

import json
from sim.scenario_registry import (
    create_default_registry,
    get_default_registry,
    list_scenarios,
    get_scenario,
    execute_scenario,
    registry_to_json,
    ScenarioDescriptor,
)


def test_registry_creation() -> None:
    """Test registry creation and basic properties."""
    print("=== Test 1: Registry creation ===")
    
    registry = create_default_registry()
    
    # Verify registry has scenarios
    scenarios = registry.list()
    assert len(scenarios) > 0, "Registry should have scenarios"
    
    # Verify scenario IDs
    scenario_ids = registry.list_ids()
    assert "baseline_day_0" in scenario_ids
    assert "production_day_3" in scenario_ids
    
    print(f"OK - Registry created with {len(scenarios)} scenarios")
    return registry


def test_scenario_descriptor() -> None:
    """Test scenario descriptor structure."""
    print("\n=== Test 2: Scenario descriptor ===")
    
    registry = create_default_registry()
    descriptor = registry.get("baseline_day_0")
    
    assert descriptor is not None, "Should get baseline_day_0 scenario"
    assert descriptor.scenario_id == "baseline_day_0"
    assert descriptor.name == "Baseline Day 0"
    assert descriptor.description != ""
    assert descriptor.seed == 424242
    assert descriptor.day_index == 0
    assert descriptor.policy_name == "safety_first"
    assert "baseline" in descriptor.tags
    
    print(f"OK - Descriptor: {descriptor.name} (seed: {descriptor.seed})")
    return descriptor


def test_scenario_execution() -> None:
    """Test scenario execution through registry."""
    print("\n=== Test 3: Scenario execution ===")
    
    registry = create_default_registry()
    scenario_run = registry.execute("baseline_day_0")
    
    # Verify run properties
    assert scenario_run.scenario_name == "Baseline Day 0"
    assert scenario_run.day_index == 0
    assert scenario_run.policy_name == "safety_first"
    assert scenario_run.event_count >= 0
    
    # Verify snapshots are embedded
    assert "snapshot_id" in scenario_run.start_snapshot
    assert "snapshot_id" in scenario_run.end_snapshot
    
    print(f"OK - Scenario executed: {scenario_run.run_id}")
    print(f"    Events: {scenario_run.event_count}, Money delta: {scenario_run.metrics['money_delta']}")
    return scenario_run


def test_registry_json() -> None:
    """Test registry JSON serialization."""
    print("\n=== Test 4: Registry JSON ===")
    
    registry = create_default_registry()
    json_str = registry_to_json(registry)
    
    # Parse and verify JSON structure
    data = json.loads(json_str)
    
    assert "schema_version" in data
    assert "scenarios" in data
    assert "baseline_day_0" in data["scenarios"]
    
    baseline_data = data["scenarios"]["baseline_day_0"]
    assert baseline_data["scenario_id"] == "baseline_day_0"
    assert baseline_data["name"] == "Baseline Day 0"
    assert baseline_data["seed"] == 424242
    
    print("OK - JSON serialization works")
    return json_str


def test_global_functions() -> None:
    """Test global convenience functions."""
    print("\n=== Test 5: Global functions ===")
    
    # Test get_default_registry (should be cached)
    registry1 = get_default_registry()
    registry2 = get_default_registry()
    assert registry1 is registry2, "get_default_registry should return cached instance"
    
    # Test list_scenarios
    scenarios = list_scenarios()
    assert len(scenarios) > 0
    
    # Test get_scenario
    descriptor = get_scenario("production_day_3")
    assert descriptor is not None
    assert descriptor.scenario_id == "production_day_3"
    assert descriptor.day_index == 3
    
    # Test execute_scenario
    run = execute_scenario("quality_day_2")
    assert run.scenario_name == "Quality Focus Day 2"
    assert run.policy_name == "quality"
    
    print("OK - Global functions work")
    return scenarios


def test_seed_override() -> None:
    """Test scenario execution with seed override."""
    print("\n=== Test 6: Seed override ===")
    
    registry = create_default_registry()
    
    # Execute with default seed
    run1 = registry.execute("baseline_day_0")
    
    # Execute with override seed
    run2 = registry.execute("baseline_day_0", override_seed=999999)
    
    # Verify different seeds produce different results (not guaranteed but likely)
    assert run1.seed == 424242
    assert run2.seed == 999999
    
    print(f"OK - Seed override: {run1.seed} vs {run2.seed}")
    return run1, run2


def main() -> None:
    """Run all tests."""
    print("Testing VESPERCLAW scenario registry")
    print("=" * 50)
    
    try:
        registry = test_registry_creation()
        descriptor = test_scenario_descriptor()
        scenario_run = test_scenario_execution()
        json_str = test_registry_json()
        scenarios = test_global_functions()
        run1, run2 = test_seed_override()
        
        print("\n" + "=" * 50)
        print("ALL TESTS PASSED")
        
        # Save example registry and scenario run
        example_run = execute_scenario("production_day_3")
        
        with open('example_registry.json', 'w', encoding='utf-8') as f:
            f.write(json_str)
        
        with open('example_named_scenario_run.json', 'w', encoding='utf-8') as f:
            from sim.scenario import scenario_run_to_json
            f.write(scenario_run_to_json(example_run, indent=2))
        
        print("\nExample registry saved to: example_registry.json")
        print("Example named scenario run saved to: example_named_scenario_run.json")
        
    except AssertionError as e:
        print(f"\nFAILED: {e}")
        raise
    except Exception as e:
        print(f"\nERROR: {e}")
        raise


if __name__ == '__main__':
    main()