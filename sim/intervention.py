"""
VESPERCLAW-compatible intervention descriptor and validation layer.

This module provides a minimal bridge between VESPERCLAW intervention
language and existing simulation surfaces, focusing on validation,
risk classification, and dry-run mapping without granting broad
mutation power.
"""

from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Dict, List, Any, Optional, Tuple
import json
from datetime import datetime
from enum import Enum

from .state import DayPlan
from .policy import Policy, SafetyFirstPolicy, GreedPolicy, QualityPolicy


class InterventionType(Enum):
    """Types of interventions supported by the validation layer."""
    PLAN_ADJUSTMENT = "plan_adjustment"
    POLICY_SWITCH = "policy_switch"
    SEED_CHANGE = "seed_change"
    UNSUPPORTED = "unsupported"


class RiskClass(Enum):
    """Risk classification for interventions."""
    R0 = "R0"  # Organizational only, no simulation impact
    R1 = "R1"  # Read-only or safe dry-run
    R2 = "R2"  # Simulation impact with rollback
    R3 = "R3"  # Major change requiring approval
    R4 = "R4"  # Frozen surface or identity change


@dataclass
class InterventionDescriptor:
    """Canonical intervention object from VESPERCLAW."""
    intervention_id: str
    timestamp: str  # ISO 8601
    schema_version: str = "1.0.0"
    intervention_type: str = ""
    requested_effect: str = ""
    parameters: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.parameters is None:
            self.parameters = {}


@dataclass
class ValidationResult:
    """Result of intervention validation and mapping."""
    intervention_id: str
    timestamp: str  # ISO 8601
    schema_version: str = "1.0.0"
    
    # Validation
    intervention_type: InterventionType = InterventionType.UNSUPPORTED
    requested_effect: str = ""
    risk_class: RiskClass = RiskClass.R4
    supported: bool = False
    
    # Rejection details
    rejection_reasons: List[str] = None
    
    # Mapping details (if supported)
    mapped_changes: Dict[str, Any] = None
    dry_run_summary: str = ""
    
    # References
    affected_surfaces: List[str] = None
    requires_approval: bool = True
    
    def __post_init__(self):
        if self.rejection_reasons is None:
            self.rejection_reasons = []
        if self.mapped_changes is None:
            self.mapped_changes = {}
        if self.affected_surfaces is None:
            self.affected_surfaces = []


class InterventionValidator:
    """Validates interventions and maps them to existing simulation surfaces."""
    
    def __init__(self):
        self.supported_types = {
            "adjust_plan": InterventionType.PLAN_ADJUSTMENT,
            "switch_policy": InterventionType.POLICY_SWITCH,
            "change_seed": InterventionType.SEED_CHANGE,
        }
        
        self.supported_policies = ["safety_first", "greed", "quality"]
    
    def validate(self, intervention: InterventionDescriptor) -> ValidationResult:
        """
        Validate an intervention and map it to existing surfaces.
        
        Args:
            intervention: Intervention descriptor
        
        Returns:
            ValidationResult with support status and mapping
        """
        # Basic validation
        if not intervention.intervention_id:
            return self._reject(intervention, ["Missing intervention_id"])
        
        if not intervention.intervention_type:
            return self._reject(intervention, ["Missing intervention_type"])
        
        # Determine intervention type
        intervention_type = self._classify_intervention(intervention)
        
        # Validate based on type
        if intervention_type == InterventionType.UNSUPPORTED:
            return self._reject(
                intervention,
                [f"Unsupported intervention type: {intervention.intervention_type}"]
            )
        
        # Type-specific validation
        if intervention_type == InterventionType.PLAN_ADJUSTMENT:
            return self._validate_plan_adjustment(intervention)
        elif intervention_type == InterventionType.POLICY_SWITCH:
            return self._validate_policy_switch(intervention)
        elif intervention_type == InterventionType.SEED_CHANGE:
            return self._validate_seed_change(intervention)
        
        # Should not reach here
        return self._reject(intervention, ["Internal validation error"])
    
    def _classify_intervention(self, intervention: InterventionDescriptor) -> InterventionType:
        """Classify intervention type based on descriptor."""
        intervention_type_str = intervention.intervention_type.lower()
        
        # Check for plan adjustments
        if any(keyword in intervention_type_str for keyword in ["plan", "adjust", "allocate", "assign"]):
            return InterventionType.PLAN_ADJUSTMENT
        
        # Check for policy switches
        if any(keyword in intervention_type_str for keyword in ["policy", "switch", "change_policy"]):
            return InterventionType.POLICY_SWITCH
        
        # Check for seed changes
        if any(keyword in intervention_type_str for keyword in ["seed", "random", "reroll"]):
            return InterventionType.SEED_CHANGE
        
        # Check explicit supported types
        for supported_key, intervention_type in self.supported_types.items():
            if supported_key in intervention_type_str:
                return intervention_type
        
        return InterventionType.UNSUPPORTED
    
    def _validate_plan_adjustment(self, intervention: InterventionDescriptor) -> ValidationResult:
        """Validate plan adjustment intervention."""
        params = intervention.parameters
        
        # Check required parameters
        if "room_id" not in params:
            return self._reject(intervention, ["Missing room_id parameter"])
        
        if "adjustment_type" not in params:
            return self._reject(intervention, ["Missing adjustment_type parameter"])
        
        room_id = params["room_id"]
        adjustment_type = params["adjustment_type"]
        
        # Validate adjustment type
        valid_adjustments = ["assign_supervisor", "allocate_workers", "change_production"]
        if adjustment_type not in valid_adjustments:
            return self._reject(
                intervention,
                [f"Invalid adjustment_type: {adjustment_type}. Must be one of: {valid_adjustments}"]
            )
        
        # Type-specific validation
        if adjustment_type == "assign_supervisor":
            if "supervisor_id" not in params:
                return self._reject(intervention, ["Missing supervisor_id for assign_supervisor"])
            
            supervisor_id = params["supervisor_id"]
            if supervisor_id not in self._get_available_supervisors():
                return self._reject(
                    intervention,
                    [f"Unknown supervisor: {supervisor_id}"]
                )
            
            mapped_changes = {
                "type": "plan_adjustment",
                "adjustment": "assign_supervisor",
                "room_id": room_id,
                "supervisor_id": supervisor_id,
                "description": f"Assign supervisor {supervisor_id} to room {room_id}",
            }
            
        elif adjustment_type == "allocate_workers":
            if "worker_count" not in params:
                return self._reject(intervention, ["Missing worker_count for allocate_workers"])
            
            worker_count = params["worker_count"]
            if not isinstance(worker_count, int) or worker_count < 0:
                return self._reject(
                    intervention,
                    ["worker_count must be a non-negative integer"]
                )
            
            mapped_changes = {
                "type": "plan_adjustment",
                "adjustment": "allocate_workers",
                "room_id": room_id,
                "worker_count": worker_count,
                "description": f"Allocate {worker_count} workers to room {room_id}",
            }
        
        elif adjustment_type == "change_production":
            if "production_plan" not in params:
                return self._reject(intervention, ["Missing production_plan for change_production"])
            
            production_plan = params["production_plan"]
            if production_plan not in ["BRAINS", "WORKERS"]:
                return self._reject(
                    intervention,
                    [f"Invalid production_plan: {production_plan}. Must be BRAINS or WORKERS"]
                )
            
            mapped_changes = {
                "type": "plan_adjustment",
                "adjustment": "change_production",
                "production_plan": production_plan,
                "description": f"Change production plan to {production_plan}",
            }
        
        # Create validation result
        return ValidationResult(
            intervention_id=intervention.intervention_id,
            timestamp=datetime.now().isoformat(),
            intervention_type=InterventionType.PLAN_ADJUSTMENT,
            requested_effect=intervention.requested_effect,
            risk_class=RiskClass.R2,  # Simulation impact with rollback
            supported=True,
            mapped_changes=mapped_changes,
            dry_run_summary=f"Dry-run: Would adjust plan for room {room_id} ({adjustment_type})",
            affected_surfaces=["day_plan", "simulation_inputs"],
            requires_approval=True,  # R2 requires approval
        )
    
    def _validate_policy_switch(self, intervention: InterventionDescriptor) -> ValidationResult:
        """Validate policy switch intervention."""
        params = intervention.parameters
        
        # Check required parameters
        if "policy_name" not in params:
            return self._reject(intervention, ["Missing policy_name parameter"])
        
        policy_name = params["policy_name"]
        
        # Validate policy name
        if policy_name not in self.supported_policies:
            return self._reject(
                intervention,
                [f"Unsupported policy: {policy_name}. Supported: {self.supported_policies}"]
            )
        
        mapped_changes = {
            "type": "policy_switch",
            "policy_name": policy_name,
            "description": f"Switch to {policy_name} policy",
        }
        
        return ValidationResult(
            intervention_id=intervention.intervention_id,
            timestamp=datetime.now().isoformat(),
            intervention_type=InterventionType.POLICY_SWITCH,
            requested_effect=intervention.requested_effect,
            risk_class=RiskClass.R1,  # Read-only/safe dry-run (policy is choice logic)
            supported=True,
            mapped_changes=mapped_changes,
            dry_run_summary=f"Dry-run: Would switch to {policy_name} policy",
            affected_surfaces=["policy", "event_choices"],
            requires_approval=False,  # R1 is self-approvable
        )
    
    def _validate_seed_change(self, intervention: InterventionDescriptor) -> ValidationResult:
        """Validate seed change intervention."""
        params = intervention.parameters
        
        # Check required parameters
        if "new_seed" not in params:
            return self._reject(intervention, ["Missing new_seed parameter"])
        
        new_seed = params["new_seed"]
        
        # Validate seed
        if not isinstance(new_seed, int):
            return self._reject(intervention, ["new_seed must be an integer"])
        
        if new_seed < 0:
            return self._reject(intervention, ["new_seed must be non-negative"])
        
        mapped_changes = {
            "type": "seed_change",
            "new_seed": new_seed,
            "description": f"Change random seed to {new_seed}",
        }
        
        return ValidationResult(
            intervention_id=intervention.intervention_id,
            timestamp=datetime.now().isoformat(),
            intervention_type=InterventionType.SEED_CHANGE,
            requested_effect=intervention.requested_effect,
            risk_class=RiskClass.R1,  # Read-only/safe dry-run (seed affects randomness)
            supported=True,
            mapped_changes=mapped_changes,
            dry_run_summary=f"Dry-run: Would change random seed to {new_seed}",
            affected_surfaces=["randomness", "determinism"],
            requires_approval=False,  # R1 is self-approvable
        )
    
    def _reject(self, intervention: InterventionDescriptor, reasons: List[str]) -> ValidationResult:
        """Create a rejection validation result."""
        return ValidationResult(
            intervention_id=intervention.intervention_id,
            timestamp=datetime.now().isoformat(),
            intervention_type=InterventionType.UNSUPPORTED,
            requested_effect=intervention.requested_effect,
            risk_class=RiskClass.R4,  # Unsupported = high risk
            supported=False,
            rejection_reasons=reasons,
            dry_run_summary=f"Rejected: {', '.join(reasons)}",
            affected_surfaces=[],
            requires_approval=True,
        )
    
    def _get_available_supervisors(self) -> List[str]:
        """Get list of available supervisors (hardcoded for now)."""
        return ["LIMEN", "STILETTO", "CATHEXIS", "RIVET_WITCH", "THRUM", "FORGE_UNKNOWN"]


def validate_intervention(intervention_dict: Dict[str, Any]) -> ValidationResult:
    """
    Validate an intervention from dictionary.
    
    Args:
        intervention_dict: Dictionary with intervention data
    
    Returns:
        ValidationResult
    """
    # Create descriptor
    descriptor = InterventionDescriptor(**intervention_dict)
    
    # Validate
    validator = InterventionValidator()
    return validator.validate(descriptor)


def validation_to_json(result: ValidationResult, indent: int = 2) -> str:
    """
    Convert ValidationResult to JSON string.
    
    Args:
        result: ValidationResult object
        indent: JSON indentation level
    
    Returns:
        JSON string representation
    """
    # Convert to dict
    data = asdict(result)
    
    # Convert enums to strings
    data["intervention_type"] = data["intervention_type"].value
    data["risk_class"] = data["risk_class"].value
    
    return json.dumps(data, indent=indent)


def create_example_intervention(
    intervention_type: str,
    effect: str,
    parameters: Dict[str, Any],
) -> InterventionDescriptor:
    """Create an example intervention descriptor."""
    return InterventionDescriptor(
        intervention_id=f"int_{intervention_type}_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
        timestamp=datetime.now().isoformat(),
        intervention_type=intervention_type,
        requested_effect=effect,
        parameters=parameters,
    )