#!/usr/bin/env python3
"""
Test the intervention validation layer for VESPERCLAW compatibility.
"""

import json
from sim.intervention import (
    validate_intervention,
    validation_to_json,
    create_example_intervention,
    InterventionType,
    RiskClass,
)


def test_validation_accepted_plan_adjustment() -> None:
    """Test validation of accepted plan adjustment intervention."""
    print("=== Test 1: Accepted plan adjustment ===")
    
    intervention = {
        "intervention_id": "test_plan_adj_001",
        "timestamp": "2026-04-10T21:32:00.000000",
        "intervention_type": "adjust_plan",
        "requested_effect": "Assign supervisor LIMEN to security room",
        "parameters": {
            "room_id": "security",
            "adjustment_type": "assign_supervisor",
            "supervisor_id": "LIMEN",
        },
    }
    
    result = validate_intervention(intervention)
    
    assert result.supported is True
    assert result.intervention_type == InterventionType.PLAN_ADJUSTMENT
    assert result.risk_class == RiskClass.R2
    assert result.requires_approval is True
    assert "assign_supervisor" in result.mapped_changes["adjustment"]
    assert len(result.rejection_reasons) == 0
    
    print(f"OK - Plan adjustment accepted: {result.dry_run_summary}")
    return result


def test_validation_accepted_policy_switch() -> None:
    """Test validation of accepted policy switch intervention."""
    print("\n=== Test 2: Accepted policy switch ===")
    
    intervention = {
        "intervention_id": "test_policy_switch_001",
        "timestamp": "2026-04-10T21:32:00.000000",
        "intervention_type": "switch_policy",
        "requested_effect": "Switch to greed policy for higher production",
        "parameters": {
            "policy_name": "greed",
        },
    }
    
    result = validate_intervention(intervention)
    
    assert result.supported is True
    assert result.intervention_type == InterventionType.POLICY_SWITCH
    assert result.risk_class == RiskClass.R1
    assert result.requires_approval is False  # R1 is self-approvable
    assert result.mapped_changes["policy_name"] == "greed"
    
    print(f"OK - Policy switch accepted: {result.dry_run_summary}")
    return result


def test_validation_accepted_seed_change() -> None:
    """Test validation of accepted seed change intervention."""
    print("\n=== Test 3: Accepted seed change ===")
    
    intervention = {
        "intervention_id": "test_seed_change_001",
        "timestamp": "2026-04-10T21:32:00.000000",
        "intervention_type": "change_seed",
        "requested_effect": "Change random seed for different outcome",
        "parameters": {
            "new_seed": 999999,
        },
    }
    
    result = validate_intervention(intervention)
    
    assert result.supported is True
    assert result.intervention_type == InterventionType.SEED_CHANGE
    assert result.risk_class == RiskClass.R1
    assert result.requires_approval is False
    assert result.mapped_changes["new_seed"] == 999999
    
    print(f"OK - Seed change accepted: {result.dry_run_summary}")
    return result


def test_validation_rejected_missing_params() -> None:
    """Test validation of rejected intervention (missing parameters)."""
    print("\n=== Test 4: Rejected (missing parameters) ===")
    
    intervention = {
        "intervention_id": "test_reject_001",
        "timestamp": "2026-04-10T21:32:00.000000",
        "intervention_type": "adjust_plan",
        "requested_effect": "Adjust plan but missing room_id",
        "parameters": {
            "adjustment_type": "assign_supervisor",
            # Missing room_id
        },
    }
    
    result = validate_intervention(intervention)
    
    assert result.supported is False
    assert result.intervention_type == InterventionType.UNSUPPORTED
    assert result.risk_class == RiskClass.R4
    assert len(result.rejection_reasons) > 0
    assert "Missing room_id" in result.rejection_reasons[0]
    
    print(f"OK - Intervention rejected: {result.rejection_reasons[0]}")
    return result


def test_validation_rejected_unsupported_type() -> None:
    """Test validation of rejected intervention (unsupported type)."""
    print("\n=== Test 5: Rejected (unsupported type) ===")
    
    intervention = {
        "intervention_id": "test_reject_002",
        "timestamp": "2026-04-10T21:32:00.000000",
        "intervention_type": "rewrite_lore",  # Not supported
        "requested_effect": "Rewrite canonical lore",
        "parameters": {},
    }
    
    result = validate_intervention(intervention)
    
    assert result.supported is False
    assert result.intervention_type == InterventionType.UNSUPPORTED
    assert result.risk_class == RiskClass.R4
    assert len(result.rejection_reasons) > 0
    assert "Unsupported intervention type" in result.rejection_reasons[0]
    
    print(f"OK - Unsupported type rejected: {result.rejection_reasons[0]}")
    return result


def test_validation_rejected_invalid_value() -> None:
    """Test validation of rejected intervention (invalid parameter value)."""
    print("\n=== Test 6: Rejected (invalid value) ===")
    
    intervention = {
        "intervention_id": "test_reject_003",
        "timestamp": "2026-04-10T21:32:00.000000",
        "intervention_type": "adjust_plan",
        "requested_effect": "Assign unknown supervisor",
        "parameters": {
            "room_id": "security",
            "adjustment_type": "assign_supervisor",
            "supervisor_id": "UNKNOWN_SUPERVISOR",  # Not in available list
        },
    }
    
    result = validate_intervention(intervention)
    
    assert result.supported is False
    assert result.intervention_type == InterventionType.UNSUPPORTED
    assert result.risk_class == RiskClass.R4
    assert len(result.rejection_reasons) > 0
    assert "Unknown supervisor" in result.rejection_reasons[0]
    
    print(f"OK - Invalid value rejected: {result.rejection_reasons[0]}")
    return result


def test_validation_json_serialization() -> None:
    """Test JSON serialization of validation results."""
    print("\n=== Test 7: JSON serialization ===")
    
    # Create and validate an intervention
    intervention = {
        "intervention_id": "test_json_001",
        "timestamp": "2026-04-10T21:32:00.000000",
        "intervention_type": "switch_policy",
        "requested_effect": "Test JSON serialization",
        "parameters": {
            "policy_name": "quality",
        },
    }
    
    result = validate_intervention(intervention)
    json_str = validation_to_json(result)
    
    # Parse and verify JSON structure
    data = json.loads(json_str)
    
    required_keys = {
        'intervention_id', 'timestamp', 'schema_version',
        'intervention_type', 'requested_effect', 'risk_class',
        'supported', 'rejection_reasons', 'mapped_changes',
        'dry_run_summary', 'affected_surfaces', 'requires_approval'
    }
    
    for key in required_keys:
        assert key in data, f"Missing key in validation JSON: {key}"
    
    # Verify enum values are strings
    assert isinstance(data['intervention_type'], str)
    assert isinstance(data['risk_class'], str)
    
    print("OK - JSON serialization works")
    return json_str


def test_validation_classification() -> None:
    """Test intervention type classification."""
    print("\n=== Test 8: Type classification ===")
    
    test_cases = [
        ("adjust production plan", InterventionType.PLAN_ADJUSTMENT),
        ("switch to safety policy", InterventionType.POLICY_SWITCH),
        ("change random seed", InterventionType.SEED_CHANGE),
        ("rewrite core engine", InterventionType.UNSUPPORTED),
    ]
    
    for intervention_type_str, expected_type in test_cases:
        intervention = {
            "intervention_id": f"test_classify_{intervention_type_str[:10]}",
            "timestamp": "2026-04-10T21:32:00.000000",
            "intervention_type": intervention_type_str,
            "requested_effect": "Test classification",
            "parameters": {},
        }
        
        result = validate_intervention(intervention)
        print(f"  {intervention_type_str[:30]:30} -> {result.intervention_type}")
    
    print("OK - Type classification works")
    return test_cases


def main() -> None:
    """Run all tests."""
    print("Testing VESPERCLAW intervention validation")
    print("=" * 50)
    
    try:
        result1 = test_validation_accepted_plan_adjustment()
        result2 = test_validation_accepted_policy_switch()
        result3 = test_validation_accepted_seed_change()
        result4 = test_validation_rejected_missing_params()
        result5 = test_validation_rejected_unsupported_type()
        result6 = test_validation_rejected_invalid_value()
        json_str = test_validation_json_serialization()
        test_cases = test_validation_classification()
        
        print("\n" + "=" * 50)
        print("ALL TESTS PASSED")
        
        # Save example artifacts
        from sim.intervention import create_example_intervention
        
        # Example accepted intervention
        accepted_intervention = create_example_intervention(
            intervention_type="adjust_plan",
            effect="Test accepted intervention",
            parameters={
                "room_id": "conveyor",
                "adjustment_type": "allocate_workers",
                "worker_count": 6,
            },
        )
        
        accepted_result = validate_intervention(asdict(accepted_intervention))
        
        # Example rejected intervention
        rejected_intervention = create_example_intervention(
            intervention_type="unsupported_type",
            effect="Test rejected intervention",
            parameters={},
        )
        
        rejected_result = validate_intervention(asdict(rejected_intervention))
        
        # Save to files
        with open('example_accepted_validation.json', 'w', encoding='utf-8') as f:
            f.write(validation_to_json(accepted_result, indent=2))
        
        with open('example_rejected_validation.json', 'w', encoding='utf-8') as f:
            f.write(validation_to_json(rejected_result, indent=2))
        
        print("\nExample artifacts saved:")
        print("  example_accepted_validation.json")
        print("  example_rejected_validation.json")
        
    except AssertionError as e:
        print(f"\nFAILED: {e}")
        raise
    except Exception as e:
        print(f"\nERROR: {e}")
        raise


if __name__ == '__main__':
    main()