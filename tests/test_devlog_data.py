#!/usr/bin/env python3
"""
Test the minimal devlog data generator for VESPERCLAW.
"""

import json
from sim.devlog_data import (
    DevlogDataGenerator,
    DevlogData,
    NarrativeFragment,
    EvidenceReference,
    BeliefContext,
    NarrativeType,
    generate_example_devlog_data,
)


def test_devlog_data_creation() -> None:
    """Test DevlogData creation and structure."""
    print("=== Test 1: DevlogData creation ===")
    
    devlog_data = DevlogData(
        devlog_id="test_devlog_001",
        timestamp="2026-04-11T11:43:00.000000",
        cycle_id="test_cycle_001",
        cycle_mode="observe",
        title_stub="Test devlog",
        summary_stub="Test summary",
        founder_review_needed=False,
        workspace_health="healthy",
    )
    
    # Verify structure
    assert devlog_data.devlog_id == "test_devlog_001"
    assert devlog_data.cycle_id == "test_cycle_001"
    assert devlog_data.cycle_mode == "observe"
    assert devlog_data.title_stub == "Test devlog"
    assert devlog_data.summary_stub == "Test summary"
    assert devlog_data.founder_review_needed is False
    assert devlog_data.workspace_health == "healthy"
    assert devlog_data.schema_version == "1.0.0"
    
    print(f"OK - DevlogData created: {devlog_data.devlog_id}")
    return devlog_data


def test_narrative_fragment_creation() -> None:
    """Test NarrativeFragment creation and structure."""
    print("\n=== Test 2: NarrativeFragment creation ===")
    
    fragment = NarrativeFragment(
        fragment_id="test_frag_001",
        narrative_type=NarrativeType.OBSERVATION,
        text="Test narrative fragment",
        timestamp="2026-04-11T11:43:00.000000",
        confidence=0.8,
        evidence_refs=["evidence_001", "evidence_002"],
        belief_refs=["belief_001"],
        cycle_ref="test_cycle_001",
    )
    
    # Verify structure
    assert fragment.fragment_id == "test_frag_001"
    assert fragment.narrative_type == NarrativeType.OBSERVATION
    assert fragment.text == "Test narrative fragment"
    assert fragment.confidence == 0.8
    assert len(fragment.evidence_refs) == 2
    assert len(fragment.belief_refs) == 1
    assert fragment.cycle_ref == "test_cycle_001"
    
    print(f"OK - NarrativeFragment created: {fragment.fragment_id}")
    return fragment


def test_evidence_reference_creation() -> None:
    """Test EvidenceReference creation and structure."""
    print("\n=== Test 3: EvidenceReference creation ===")
    
    evidence = EvidenceReference(
        ref_id="test_evidence_001",
        artifact_type="snapshot",
        artifact_path="traces/test_snapshot.json",
        description="Test evidence description",
        significance="high",
    )
    
    # Verify structure
    assert evidence.ref_id == "test_evidence_001"
    assert evidence.artifact_type == "snapshot"
    assert evidence.artifact_path == "traces/test_snapshot.json"
    assert evidence.description == "Test evidence description"
    assert evidence.significance == "high"
    
    print(f"OK - EvidenceReference created: {evidence.ref_id}")
    return evidence


def test_belief_context_creation() -> None:
    """Test BeliefContext creation and structure."""
    print("\n=== Test 4: BeliefContext creation ===")
    
    belief_context = BeliefContext(
        belief_id="test_belief_001",
        statement="Test belief statement",
        confidence=0.75,
        category="simulation",
        relevance="Test relevance",
    )
    
    # Verify structure
    assert belief_context.belief_id == "test_belief_001"
    assert belief_context.statement == "Test belief statement"
    assert belief_context.confidence == 0.75
    assert belief_context.category == "simulation"
    assert belief_context.relevance == "Test relevance"
    
    print(f"OK - BeliefContext created: {belief_context.belief_id}")
    return belief_context


def test_devlog_generator_creation() -> None:
    """Test DevlogDataGenerator creation."""
    print("\n=== Test 5: DevlogDataGenerator creation ===")
    
    generator = DevlogDataGenerator()
    
    # Verify generator exists
    assert generator is not None
    assert isinstance(generator, DevlogDataGenerator)
    
    print("OK - DevlogDataGenerator created")
    return generator


def test_json_serialization() -> None:
    """Test JSON serialization of devlog data."""
    print("\n=== Test 6: JSON serialization ===")
    
    devlog_data = DevlogData(
        devlog_id="test_serialization_001",
        timestamp="2026-04-11T11:43:00.000000",
        cycle_id="test_cycle_001",
        cycle_mode="observe",
        title_stub="Test serialization",
    )
    
    # Add a narrative fragment
    fragment = NarrativeFragment(
        fragment_id="test_frag_serial",
        narrative_type=NarrativeType.OBSERVATION,
        text="Test serialization fragment",
        timestamp="2026-04-11T11:43:00.000000",
    )
    devlog_data.narrative_fragments.append(fragment)
    
    # Serialize to JSON
    generator = DevlogDataGenerator()
    json_str = generator.devlog_data_to_json(devlog_data, indent=2)
    
    # Parse back and verify
    parsed = json.loads(json_str)
    assert parsed["devlog_id"] == "test_serialization_001"
    assert parsed["cycle_id"] == "test_cycle_001"
    assert parsed["cycle_mode"] == "observe"
    assert len(parsed["narrative_fragments"]) == 1
    assert parsed["narrative_fragments"][0]["fragment_id"] == "test_frag_serial"
    
    print("OK - JSON serialization works")
    return json_str


def test_example_generation() -> None:
    """Test example devlog data generation."""
    print("\n=== Test 7: Example generation ===")
    
    devlog_data = generate_example_devlog_data()
    
    # Verify example structure
    assert devlog_data.devlog_id.startswith("devlog_")
    assert devlog_data.cycle_id.startswith("cycle_")
    assert devlog_data.cycle_mode in ["observe", "simulate", "review", "specify", "pause"]
    assert len(devlog_data.narrative_fragments) > 0
    assert len(devlog_data.evidence_references) > 0
    assert len(devlog_data.belief_contexts) > 0
    
    print(f"OK - Example devlog data generated: {devlog_data.devlog_id}")
    return devlog_data


def test_narrative_type_enum() -> None:
    """Test NarrativeType enum values."""
    print("\n=== Test 8: NarrativeType enum ===")
    
    type_values = {nt.value for nt in NarrativeType}
    expected_types = {
        "observation", "decision", "evidence", "belief",
        "tension", "outcome", "next_step"
    }
    assert type_values == expected_types
    
    print(f"OK - NarrativeType enum has correct values: {len(type_values)} types")
    return type_values


def main() -> None:
    """Run all tests."""
    print("Testing minimal devlog data generator")
    print("=" * 50)
    
    try:
        devlog_data1 = test_devlog_data_creation()
        fragment1 = test_narrative_fragment_creation()
        evidence1 = test_evidence_reference_creation()
        belief_context1 = test_belief_context_creation()
        generator = test_devlog_generator_creation()
        json_str = test_json_serialization()
        example_devlog = test_example_generation()
        narrative_types = test_narrative_type_enum()
        
        print("\n" + "=" * 50)
        print("ALL TESTS PASSED")
        
        # Save example artifact to traces/ directory
        import os
        from sim.devlog_data import DevlogDataGenerator
        
        # Generate and save example
        example_generator = DevlogDataGenerator()
        example_filename = example_generator.save_devlog_data(
            example_devlog,
            "traces/2026-04-11_devlog-data-001_example.json"
        )
        
        print(f"\nExample artifact saved: {example_filename}")
        print(f"  Devlog ID: {example_devlog.devlog_id}")
        print(f"  Cycle ID: {example_devlog.cycle_id}")
        print(f"  Narrative fragments: {len(example_devlog.narrative_fragments)}")
        print(f"  Evidence references: {len(example_devlog.evidence_references)}")
        print(f"  Belief contexts: {len(example_devlog.belief_contexts)}")
        
    except AssertionError as e:
        print(f"\nFAILED: {e}")
        raise
    except Exception as e:
        print(f"\nERROR: {e}")
        raise


if __name__ == '__main__':
    main()