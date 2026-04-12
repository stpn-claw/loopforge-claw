"""
VESPERCLAW-compatible scenario registry for Loopforge simulation.

This module provides a small canonical set of named scenarios that
VESPERCLAW can reference consistently for observation and evaluation.
"""

from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Dict, List, Any, Optional
import json

from .specs import GameSpec, build_default_spec
from .state import GameState, default_state, DayPlan
from .policy import Policy, default_policies, SafetyFirstPolicy, GreedPolicy, QualityPolicy
from .scenario import ScenarioInputs, run_scenario, ScenarioRun, scenario_run_to_json


@dataclass
class ScenarioDescriptor:
    """Canonical description of a named scenario."""
    scenario_id: str
    name: str
    description: str
    seed: int
    day_index: int
    plan_template: Dict[str, Any]  # Template for DayPlan creation
    policy_name: str
    tags: List[str]
    schema_version: str = "1.0.0"


@dataclass
class ScenarioRegistry:
    """Registry of canonical scenarios."""
    scenarios: Dict[str, ScenarioDescriptor]
    
    def get(self, scenario_id: str) -> Optional[ScenarioDescriptor]:
        """Get scenario descriptor by ID."""
        return self.scenarios.get(scenario_id)
    
    def list(self) -> List[ScenarioDescriptor]:
        """List all scenarios."""
        return list(self.scenarios.values())
    
    def list_ids(self) -> List[str]:
        """List all scenario IDs."""
        return list(self.scenarios.keys())
    
    def execute(self, scenario_id: str, override_seed: Optional[int] = None) -> ScenarioRun:
        """
        Execute a named scenario.
        
        Args:
            scenario_id: Scenario identifier
            override_seed: Optional seed override
        
        Returns:
            ScenarioRun result
        """
        descriptor = self.get(scenario_id)
        if descriptor is None:
            raise ValueError(f"Scenario not found: {scenario_id}")
        
        # Use override seed if provided, otherwise use descriptor seed
        seed = override_seed if override_seed is not None else descriptor.seed
        
        # Build spec and state
        spec = build_default_spec()
        initial_state = default_state(spec, descriptor.day_index)
        
        # Create plan from template
        plan = _create_plan_from_template(descriptor.plan_template, descriptor.day_index)
        
        # Get policy by name
        policy = _get_policy_by_name(descriptor.policy_name)
        if policy is None:
            raise ValueError(f"Policy not found: {descriptor.policy_name}")
        
        # Create inputs and run scenario
        inputs = ScenarioInputs(
            scenario_name=descriptor.name,
            seed=seed,
            day_index=descriptor.day_index,
            plan=plan,
            policy=policy,
            spec=spec,
            initial_state=initial_state,
        )
        
        return run_scenario(inputs)


def _create_plan_from_template(template: Dict[str, Any], day_index: int) -> DayPlan:
    """Create a DayPlan from template dictionary."""
    supervisor_assignment = template.get("supervisor_assignment", {})
    workers_allocated = template.get("workers_allocated", {})
    
    # Determine production plan based on day index
    production_plan = "BRAINS"  # Default
    if day_index >= 3:
        production_plan = template.get("production_plan", "BRAINS")
    
    return DayPlan(
        supervisor_assignment=supervisor_assignment,
        workers_allocated=workers_allocated,
        production_plan=production_plan,
    )


def _get_policy_by_name(policy_name: str) -> Optional[Policy]:
    """Get policy object by name."""
    policies = default_policies()
    for policy in policies:
        if policy.name == policy_name:
            return policy
    
    # Fallback to known policy types
    if policy_name == "safety_first":
        return SafetyFirstPolicy("safety_first")
    elif policy_name == "greed":
        return GreedPolicy("greed")
    elif policy_name == "quality":
        return QualityPolicy("quality")
    
    return None


def create_default_registry() -> ScenarioRegistry:
    """Create the default scenario registry with canonical scenarios."""
    
    # Baseline scenario: minimal operation
    baseline_template = {
        "supervisor_assignment": {
            "security": "LIMEN",
            "conveyor": "STILETTO",
        },
        "workers_allocated": {
            "security": 4,
            "conveyor": 4,
        },
        "production_plan": "BRAINS",
    }
    
    # Production focus scenario: maximize brains output
    production_focus_template = {
        "supervisor_assignment": {
            "security": "LIMEN",
            "conveyor": "STILETTO",
            "burnin_theatre": "CATHEXIS",
        },
        "workers_allocated": {
            "security": 6,
            "conveyor": 8,
            "burnin_theatre": 5,
        },
        "production_plan": "BRAINS",
    }
    
    # Worker growth scenario: focus on converting brains to workers
    worker_growth_template = {
        "supervisor_assignment": {
            "security": "LIMEN",
            "conveyor": "STILETTO",
            "brain_forge": "FORGE_UNKNOWN",
        },
        "workers_allocated": {
            "security": 4,
            "conveyor": 4,
            "brain_forge": 7,
        },
        "production_plan": "WORKERS",
    }
    
    # Quality focus scenario: prioritize quality over quantity
    quality_focus_template = {
        "supervisor_assignment": {
            "cognition_brewery": "CATHEXIS",
            "weaving_gallery": "THRUM",
        },
        "workers_allocated": {
            "cognition_brewery": 4,
            "weaving_gallery": 4,
        },
        "production_plan": "BRAINS",
    }
    
    scenarios = {
        "baseline_day_0": ScenarioDescriptor(
            scenario_id="baseline_day_0",
            name="Baseline Day 0",
            description="Minimal operation on day 0 with safety-first policy",
            seed=424242,
            day_index=0,
            plan_template=baseline_template,
            policy_name="safety_first",
            tags=["baseline", "day0", "minimal"],
        ),
        "production_day_3": ScenarioDescriptor(
            scenario_id="production_day_3",
            name="Production Focus Day 3",
            description="Maximize brains production on day 3 with greed policy",
            seed=123456,
            day_index=3,
            plan_template=production_focus_template,
            policy_name="greed",
            tags=["production", "day3", "brains"],
        ),
        "worker_growth_day_5": ScenarioDescriptor(
            scenario_id="worker_growth_day_5",
            name="Worker Growth Day 5",
            description="Focus on converting brains to workers on day 5",
            seed=789012,
            day_index=5,
            plan_template=worker_growth_template,
            policy_name="safety_first",
            tags=["growth", "day5", "workers"],
        ),
        "quality_day_2": ScenarioDescriptor(
            scenario_id="quality_day_2",
            name="Quality Focus Day 2",
            description="Prioritize quality over quantity with quality policy",
            seed=555555,
            day_index=2,
            plan_template=quality_focus_template,
            policy_name="quality",
            tags=["quality", "day2", "craft"],
        ),
    }
    
    return ScenarioRegistry(scenarios=scenarios)


# Global default registry instance
_default_registry: Optional[ScenarioRegistry] = None


def get_default_registry() -> ScenarioRegistry:
    """Get or create the default scenario registry."""
    global _default_registry
    if _default_registry is None:
        _default_registry = create_default_registry()
    return _default_registry


def list_scenarios() -> List[ScenarioDescriptor]:
    """List all scenarios in default registry."""
    return get_default_registry().list()


def get_scenario(scenario_id: str) -> Optional[ScenarioDescriptor]:
    """Get scenario descriptor by ID from default registry."""
    return get_default_registry().get(scenario_id)


def execute_scenario(scenario_id: str, override_seed: Optional[int] = None) -> ScenarioRun:
    """Execute a named scenario from default registry."""
    return get_default_registry().execute(scenario_id, override_seed)


def execute_scenario_with_modified_plan(
    scenario_id: str,
    plan_modifications: Dict[str, Any],
    override_seed: Optional[int] = None,
) -> ScenarioRun:
    """
    Execute a scenario with modified plan template.
    
    Args:
        scenario_id: Base scenario ID
        plan_modifications: Dict with modifications to apply to plan template
        override_seed: Optional seed override
    
    Returns:
        ScenarioRun with modified plan
    """
    registry = get_default_registry()
    scenario = registry.get(scenario_id)
    if not scenario:
        raise ValueError(f"Scenario '{scenario_id}' not found")
    
    # Create modified plan template
    modified_template = scenario.plan_template.copy()
    
    # Apply modifications
    for key, value in plan_modifications.items():
        if key in modified_template:
            if isinstance(modified_template[key], dict) and isinstance(value, dict):
                # Merge nested dicts (e.g., workers_allocated)
                modified_template[key].update(value)
            else:
                # Replace value
                modified_template[key] = value
        else:
            # Add new key
            modified_template[key] = value
    
    # Use override seed if provided, otherwise use descriptor seed
    seed = override_seed if override_seed is not None else scenario.seed
    
    # Build spec and state
    spec = build_default_spec()
    initial_state = default_state(spec, scenario.day_index)
    
    # Create plan from modified template
    plan = _create_plan_from_template(modified_template, scenario.day_index)
    
    # Get policy by name
    policy = _get_policy_by_name(scenario.policy_name)
    if policy is None:
        raise ValueError(f"Policy not found: {scenario.policy_name}")
    
    # Create inputs and run scenario
    inputs = ScenarioInputs(
        scenario_name=f"{scenario.name} (modified)",
        seed=seed,
        day_index=scenario.day_index,
        plan=plan,
        policy=policy,
        spec=spec,
        initial_state=initial_state,
    )
    
    return run_scenario(inputs)


def registry_to_json(registry: ScenarioRegistry, indent: int = 2) -> str:
    """Convert registry to JSON string."""
    scenarios_dict = {}
    for scenario_id, descriptor in registry.scenarios.items():
        scenarios_dict[scenario_id] = asdict(descriptor)
    
    return json.dumps({
        "schema_version": "1.0.0",
        "scenarios": scenarios_dict,
    }, indent=indent)