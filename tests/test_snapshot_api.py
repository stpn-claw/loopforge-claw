#!/usr/bin/env python3
"""
Test the snapshot API for VESPERCLAW compatibility.
"""

import json
from sim.specs import build_default_spec
from sim.state import default_state
from sim.api import get_snapshot, snapshot_to_json, snapshot_from_json, get_snapshot_summary


def test_snapshot_basic() -> None:
    """Test basic snapshot creation and serialization."""
    print("=== Test 1: Basic snapshot creation ===")
    
    spec = build_default_spec()
    state = default_state(spec, day_index=0)
    
    # Create snapshot
    snapshot = get_snapshot(spec, state)
    
    # Verify required fields
    assert hasattr(snapshot, 'snapshot_id')
    assert hasattr(snapshot, 'timestamp')
    assert snapshot.day_index == 0
    assert snapshot.money == state.money
    assert snapshot.workers_count == state.workers_count
    assert len(snapshot.rooms) == len(spec.rooms)
    
    # Verify room data
    for room_id, room_snapshot in snapshot.rooms.items():
        assert room_snapshot.room_id == room_id
        assert room_snapshot.capacity == spec.rooms[room_id].capacity
        assert room_snapshot.throughput == spec.rooms[room_id].throughput
    
    print("✓ Basic snapshot creation passed")
    return snapshot


def test_snapshot_json_roundtrip() -> None:
    """Test JSON serialization and deserialization."""
    print("\n=== Test 2: JSON roundtrip ===")
    
    spec = build_default_spec()
    state = default_state(spec, day_index=0)
    
    # Create snapshot and convert to JSON
    snapshot1 = get_snapshot(spec, state)
    json_str = snapshot_to_json(snapshot1)
    
    # Parse JSON and reconstruct
    data = json.loads(json_str)
    assert 'snapshot_id' in data
    assert 'rooms' in data
    assert 'worker_stats' in data
    
    # Reconstruct from JSON
    snapshot2 = snapshot_from_json(json_str)
    
    # Verify reconstruction
    assert snapshot2.snapshot_id == snapshot1.snapshot_id
    assert snapshot2.day_index == snapshot1.day_index
    assert snapshot2.money == snapshot1.money
    assert len(snapshot2.rooms) == len(snapshot1.rooms)
    
    print("✓ JSON roundtrip passed")
    return json_str


def test_snapshot_summary() -> None:
    """Test summary generation."""
    print("\n=== Test 3: Snapshot summary ===")
    
    spec = build_default_spec()
    state = default_state(spec, day_index=0)
    
    snapshot = get_snapshot(spec, state)
    summary = get_snapshot_summary(snapshot)
    
    # Verify summary fields
    required_keys = {'day', 'money', 'total_workers', 'workers_assigned', 
                     'rooms_operational', 'avg_tension', 'risk_meter', 
                     'reputation', 'event_count', 'chaos_total'}
    
    for key in required_keys:
        assert key in summary, f"Missing key in summary: {key}"
    
    print("✓ Summary generation passed")
    print(f"  Summary: {summary}")
    return summary


def main() -> None:
    """Run all tests."""
    print("Testing VESPERCLAW snapshot API")
    print("=" * 40)
    
    try:
        snapshot = test_snapshot_basic()
        json_str = test_snapshot_json_roundtrip()
        summary = test_snapshot_summary()
        
        print("\n" + "=" * 40)
        print("ALL TESTS PASSED")
        print("\nExample snapshot summary:")
        print(json.dumps(summary, indent=2))
        
        # Save example snapshot for inspection
        with open('example_snapshot.json', 'w') as f:
            f.write(snapshot_to_json(snapshot, indent=2))
        print("\nExample snapshot saved to: example_snapshot.json")
        
    except AssertionError as e:
        print(f"\n✗ TEST FAILED: {e}")
        raise
    except Exception as e:
        print(f"\n✗ UNEXPECTED ERROR: {e}")
        raise


if __name__ == '__main__':
    main()