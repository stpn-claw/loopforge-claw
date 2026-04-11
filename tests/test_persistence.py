#!/usr/bin/env python3
"""
Test the VESPERCLAW state and belief persistence layer.
"""

import json
import tempfile
import os
from dataclasses import asdict
from sim.persistence import (
    PersistenceManager,
    ClawState,
    BeliefRegistry,
    Belief,
    BeliefUpdate,
    BeliefCategory,
    BeliefStatus,
    create_example_claw_state,
    create_example_belief_registry,
    create_example_belief_update_log,
)


def test_claw_state_creation() -> None:
    """Test Claw state creation and structure."""
    print("=== Test 1: Claw state creation ===")
    
    state = ClawState(
        active_season_name="Test Season",
        current_prime_goal="Test prime goal",
        current_season_goal="Test season goal",
        current_short_arc_goal="Test short arc goal",
        current_cycle_goal="Test cycle goal",
        impulse_salience=["test", "impulse"],
        recent_triumphs=["triumph1", "triumph2"],
        recent_regrets=["regret1", "regret2"],
        workspace_health="healthy",
        last_cycle_id="cycle_test_001",
        pending_approvals=["approval1"],
        open_regressions=["regression1"],
    )
    
    # Verify structure
    assert state.schema_version == "1.0.0"
    assert state.active_season_name == "Test Season"
    assert state.current_prime_goal == "Test prime goal"
    assert len(state.impulse_salience) == 2
    assert len(state.recent_triumphs) == 2
    assert len(state.recent_regrets) == 2
    assert state.workspace_health == "healthy"
    assert state.last_cycle_id == "cycle_test_001"
    assert len(state.pending_approvals) == 1
    assert len(state.open_regressions) == 1
    
    print(f"OK - Claw state created: {state.active_season_name}")
    return state


def test_belief_creation() -> None:
    """Test belief creation and structure."""
    print("\n=== Test 2: Belief creation ===")
    
    belief = Belief(
        belief_id="test_belief_001",
        statement="Test belief statement",
        category=BeliefCategory.SIMULATION,
        confidence=0.75,
        origin="Test origin",
        supporting_evidence=["evidence1", "evidence2"],
        counterevidence=["counter1"],
        status=BeliefStatus.ACTIVE,
        behavioral_implications=["implication1"],
        last_reaffirmed_at="2026-04-11T08:22:00.000000",
        last_challenged_at=None,
    )
    
    # Verify structure
    assert belief.belief_id == "test_belief_001"
    assert belief.statement == "Test belief statement"
    assert belief.category == BeliefCategory.SIMULATION
    assert belief.confidence == 0.75
    assert belief.origin == "Test origin"
    assert len(belief.supporting_evidence) == 2
    assert len(belief.counterevidence) == 1
    assert belief.status == BeliefStatus.ACTIVE
    assert len(belief.behavioral_implications) == 1
    assert belief.last_reaffirmed_at is not None
    assert belief.last_challenged_at is None
    
    print(f"OK - Belief created: {belief.belief_id}")
    return belief


def test_belief_update_creation() -> None:
    """Test belief update creation and structure."""
    print("\n=== Test 3: Belief update creation ===")
    
    update = BeliefUpdate(
        update_id="test_update_001",
        timestamp="2026-04-11T08:22:00.000000",
        belief_id="test_belief_001",
        old_confidence=0.5,
        new_confidence=0.75,
        reason="Test reason for update",
        linked_cycle_id="cycle_test_001",
        evidence_refs=["evidence1", "evidence2"],
    )
    
    # Verify structure
    assert update.update_id == "test_update_001"
    assert update.belief_id == "test_belief_001"
    assert update.old_confidence == 0.5
    assert update.new_confidence == 0.75
    assert update.reason == "Test reason for update"
    assert update.linked_cycle_id == "cycle_test_001"
    assert len(update.evidence_refs) == 2
    
    print(f"OK - Belief update created: {update.update_id}")
    return update


def test_persistence_manager_save_load() -> None:
    """Test saving and loading persistence artifacts."""
    print("\n=== Test 4: Persistence manager save/load ===")
    
    # Create temporary directory for testing
    with tempfile.TemporaryDirectory() as temp_dir:
        manager = PersistenceManager(workspace_root=temp_dir)
        
        # Create and save Claw state
        state = create_example_claw_state()
        state_path = manager.save_claw_state(state, "test_claw_state.json")
        
        assert os.path.exists(state_path)
        
        # Load and verify Claw state
        loaded_state = manager.load_claw_state("test_claw_state.json")
        
        assert loaded_state.active_season_name == state.active_season_name
        assert loaded_state.current_prime_goal == state.current_prime_goal
        assert loaded_state.timestamp == state.timestamp  # Should be preserved
        
        # Create and save belief registry
        registry = create_example_belief_registry()
        registry_path = manager.save_belief_registry(registry, "test_belief_registry.json")
        
        assert os.path.exists(registry_path)
        
        # Load and verify belief registry
        loaded_registry = manager.load_belief_registry("test_belief_registry.json")
        
        assert len(loaded_registry.beliefs) == len(registry.beliefs)
        assert len(loaded_registry.update_history) == len(registry.update_history)
        
        # Verify belief categories are restored correctly
        for belief_id, belief in loaded_registry.beliefs.items():
            assert isinstance(belief.category, BeliefCategory)
            assert isinstance(belief.status, BeliefStatus)
        
        print(f"OK - Save/load works: {len(loaded_registry.beliefs)} beliefs loaded")
        return manager


def test_belief_management() -> None:
    """Test belief management operations."""
    print("\n=== Test 5: Belief management ===")
    
    with tempfile.TemporaryDirectory() as temp_dir:
        manager = PersistenceManager(workspace_root=temp_dir)
        registry = BeliefRegistry()
        
        # Add a belief
        belief = manager.add_belief(
            registry,
            statement="Test belief for management",
            category=BeliefCategory.INTERVENTION,
            confidence=0.6,
            origin="Test management",
            supporting_evidence=["test evidence"],
            behavioral_implications=["test implication"],
        )
        
        assert belief.belief_id in registry.beliefs
        assert len(registry.beliefs) == 1
        
        # Record an update
        update = manager.record_belief_update(
            registry,
            belief_id=belief.belief_id,
            new_confidence=0.8,
            reason="Test update reason",
            linked_cycle_id="cycle_test_002",
            evidence_refs=["new evidence"],
        )
        
        assert len(registry.update_history) == 1
        assert registry.update_history[0].update_id == update.update_id
        assert registry.beliefs[belief.belief_id].confidence == 0.8
        
        # Test belief queries
        active_beliefs = manager.get_active_beliefs(registry)
        assert len(active_beliefs) == 1
        
        intervention_beliefs = manager.get_beliefs_by_category(registry, BeliefCategory.INTERVENTION)
        assert len(intervention_beliefs) == 1
        
        high_conf_beliefs = manager.get_high_confidence_beliefs(registry, threshold=0.7)
        assert len(high_conf_beliefs) == 1  # Confidence is 0.8
        
        recent_updates = manager.get_recent_updates(registry, limit=5)
        assert len(recent_updates) == 1
        
        print(f"OK - Belief management works: {len(registry.beliefs)} beliefs, {len(registry.update_history)} updates")
        return registry


def test_example_creation() -> None:
    """Test example creation functions."""
    print("\n=== Test 6: Example creation ===")
    
    # Test example Claw state
    example_state = create_example_claw_state()
    
    assert example_state.active_season_name == "Bootstrap Season"
    assert example_state.current_prime_goal == "Establish VESPERCLAW capability integration"
    assert len(example_state.impulse_salience) > 0
    assert len(example_state.recent_triumphs) > 0
    assert len(example_state.recent_regrets) > 0
    
    # Test example belief registry
    example_registry = create_example_belief_registry()
    
    assert len(example_registry.beliefs) >= 3
    assert len(example_registry.update_history) >= 1
    
    # Test example update log
    example_updates = create_example_belief_update_log()
    
    assert len(example_updates) >= 2
    for update in example_updates:
        assert update.old_confidence is not None
        assert update.new_confidence is not None
        assert update.belief_id.startswith("belief_")
    
    print(f"OK - Example creation works: {len(example_registry.beliefs)} example beliefs")
    return example_state, example_registry, example_updates


def test_json_serialization() -> None:
    """Test JSON serialization of persistence objects."""
    print("\n=== Test 7: JSON serialization ===")
    
    # Test Claw state serialization
    state = create_example_claw_state()
    state_dict = asdict(state)
    state_json = json.dumps(state_dict, indent=2)
    
    parsed_state = json.loads(state_json)
    assert parsed_state["active_season_name"] == state.active_season_name
    assert parsed_state["schema_version"] == "1.0.0"
    
    # Test belief registry serialization
    registry = create_example_belief_registry()
    
    with tempfile.TemporaryDirectory() as temp_dir:
        manager = PersistenceManager(workspace_root=temp_dir)
        registry_path = manager.save_belief_registry(registry, "test_serialization.json")
        
        # Load and verify
        loaded = manager.load_belief_registry("test_serialization.json")
        
        # Check that enums were properly restored
        for belief in loaded.beliefs.values():
            assert isinstance(belief.category, BeliefCategory)
            assert isinstance(belief.status, BeliefStatus)
    
    print("OK - JSON serialization works with enum handling")
    return state_json


def test_enum_values() -> None:
    """Test enum values and categories."""
    print("\n=== Test 8: Enum values ===")
    
    # Test BeliefCategory enum
    category_values = {cat.value for cat in BeliefCategory}
    expected_categories = {
        "simulation", "intervention", "balance", "ui_ux",
        "performance", "founder", "system", "unknown"
    }
    assert category_values == expected_categories
    
    # Test BeliefStatus enum
    status_values = {status.value for status in BeliefStatus}
    expected_statuses = {"active", "challenged", "archived", "superseded"}
    assert status_values == expected_statuses
    
    print(f"OK - Enums have correct values: {len(category_values)} categories, {len(status_values)} statuses")
    return category_values, status_values


def main() -> None:
    """Run all tests."""
    print("Testing VESPERCLAW persistence layer")
    print("=" * 50)
    
    try:
        state1 = test_claw_state_creation()
        belief1 = test_belief_creation()
        update1 = test_belief_update_creation()
        manager = test_persistence_manager_save_load()
        registry = test_belief_management()
        example_state, example_registry, example_updates = test_example_creation()
        state_json = test_json_serialization()
        categories, statuses = test_enum_values()
        
        print("\n" + "=" * 50)
        print("ALL TESTS PASSED")
        
        # Save example artifacts to traces/ directory (for demonstration)
        # In real usage, these would go to workspace memory/ directory
        with tempfile.TemporaryDirectory() as temp_dir:
            demo_manager = PersistenceManager(workspace_root=temp_dir)
            
            # Save example Claw state
            demo_state = create_example_claw_state()
            demo_manager.save_claw_state(demo_state, "example_claw_state.json")
            
            # Save example belief registry
            demo_registry = create_example_belief_registry()
            demo_manager.save_belief_registry(demo_registry, "example_belief_registry.json")
            
            # Create example update log file
            demo_updates = create_example_belief_update_log()
            update_log_data = [asdict(update) for update in demo_updates]
            
            with open(os.path.join(temp_dir, "memory", "example_belief_update_log.json"), 'w', encoding='utf-8') as f:
                json.dump(update_log_data, f, indent=2)
            
            # Copy to traces/ for demonstration
            import shutil
            traces_dir = os.path.join(os.path.dirname(temp_dir), "..", "traces")
            os.makedirs(traces_dir, exist_ok=True)
            
            shutil.copy(
                os.path.join(temp_dir, "memory", "example_claw_state.json"),
                os.path.join(traces_dir, "2026-04-11_claw-state-001_example.json")
            )
            shutil.copy(
                os.path.join(temp_dir, "memory", "example_belief_registry.json"),
                os.path.join(traces_dir, "2026-04-11_belief-registry-001_example.json")
            )
            shutil.copy(
                os.path.join(temp_dir, "memory", "example_belief_update_log.json"),
                os.path.join(traces_dir, "2026-04-11_belief-update-log-001_example.json")
            )
        
        print("\nExample artifacts saved to traces/ directory:")
        print("  2026-04-11_claw-state-001_example.json")
        print("  2026-04-11_belief-registry-001_example.json")
        print("  2026-04-11_belief-update-log-001_example.json")
        
    except AssertionError as e:
        print(f"\nFAILED: {e}")
        raise
    except Exception as e:
        print(f"\nERROR: {e}")
        raise


if __name__ == '__main__':
    main()