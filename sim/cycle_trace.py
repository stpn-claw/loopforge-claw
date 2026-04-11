"""
VESPERCLAW-compatible cycle trace bundle generator.

This module creates canonical machine-readable cycle records that
stitch together observation/evaluation surfaces for trace discipline.
"""

from __future__ import annotations

from dataclasses import dataclass, asdict, field
from typing import Dict, List, Any, Optional, Union
import json
from datetime import datetime
from enum import Enum

from .api import get_snapshot, get_snapshot_summary
from .scenario_registry import execute_scenario
from .scenario_comparison import compare_scenarios, ScenarioComparison
from .intervention import validate_intervention, ValidationResult


class CycleMode(Enum):
    """Cycle execution modes."""
    OBSERVE = "observe"
    SPECIFY = "specify"
    IMPLEMENT = "implement"
    INSPECT = "inspect"
    SIMULATE = "simulate"
    REVIEW = "review"
    ESCALATE = "escalate"
    PAUSE = "pause"


@dataclass
class CycleTraceBundle:
    """Canonical machine-readable cycle record."""
    cycle_id: str
    timestamp: str  # ISO 8601
    schema_version: str = "1.0.0"
    
    # Cycle context
    mode: CycleMode = CycleMode.OBSERVE
    goal_stub: str = ""
    current_cycle_intent: str = ""
    
    # Observation surfaces
    observation_ref: Optional[str] = None
    observation_snapshot: Optional[Dict[str, Any]] = None
    observation_summary: Optional[str] = None
    
    # Scenario surfaces
    scenario_ref: Optional[str] = None
    scenario_run: Optional[Dict[str, Any]] = None
    scenario_name: Optional[str] = None
    scenario_seed: Optional[int] = None
    
    # Comparison surfaces
    comparison_ref: Optional[str] = None
    comparison_summary: Optional[Dict[str, Any]] = None
    comparison_id: Optional[str] = None
    
    # Intervention surfaces
    candidate_interventions: List[Dict[str, Any]] = field(default_factory=list)
    validation_results: List[Dict[str, Any]] = field(default_factory=list)
    
    # Action and outcome
    chosen_action_stub: str = ""
    expected_outcome_stub: str = ""
    actual_outcome_stub: str = ""
    
    # Next steps
    next_tension_stub: str = ""
    founder_review_needed: bool = False
    
    # Metadata
    cycle_duration_ms: Optional[int] = None
    workspace_health: str = "healthy"
    notes: List[str] = field(default_factory=list)


class CycleTraceGenerator:
    """Generates cycle trace bundles from existing surfaces."""
    
    def __init__(self):
        self.schema_version = "1.0.0"
    
    def generate_observe_cycle(
        self,
        goal_stub: str = "Observe current simulation state",
        mode: CycleMode = CycleMode.OBSERVE,
    ) -> CycleTraceBundle:
        """
        Generate an observation cycle trace.
        
        Args:
            goal_stub: Short description of cycle goal
            mode: Cycle execution mode
        
        Returns:
            CycleTraceBundle with observation data
        """
        cycle_id = f"cycle_{mode.value}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        # Get observation snapshot (create default spec and state)
        from .specs import build_default_spec
        from .state import default_state
        
        spec = build_default_spec()
        state = default_state(spec, day_index=0)
        
        snapshot = get_snapshot(spec, state)
        snapshot_summary = get_snapshot_summary(snapshot)
        
        # Create bundle
        return CycleTraceBundle(
            cycle_id=cycle_id,
            timestamp=datetime.now().isoformat(),
            mode=mode,
            goal_stub=goal_stub,
            current_cycle_intent=f"Observe simulation state via snapshot API",
            
            # Observation surfaces
            observation_snapshot=asdict(snapshot),
            observation_summary=snapshot_summary,
            
            # Placeholders for other surfaces
            chosen_action_stub="Observe only, no action taken",
            expected_outcome_stub="Snapshot captured for later comparison",
            actual_outcome_stub="Snapshot captured successfully",
            
            next_tension_stub="Awaiting directive for next cycle mode",
            founder_review_needed=False,
            
            workspace_health="healthy",
            notes=["Observation cycle generated via snapshot API"],
        )
    
    def generate_scenario_cycle(
        self,
        scenario_name: str = "baseline_day_0",
        seed: Optional[int] = None,
        goal_stub: str = "Execute scenario for baseline reference",
        mode: CycleMode = CycleMode.SIMULATE,
    ) -> CycleTraceBundle:
        """
        Generate a scenario execution cycle trace.
        
        Args:
            scenario_name: Name of scenario to execute
            seed: Optional random seed override
            goal_stub: Short description of cycle goal
            mode: Cycle execution mode
        
        Returns:
            CycleTraceBundle with scenario data
        """
        cycle_id = f"cycle_{mode.value}_{scenario_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        # Execute scenario
        scenario_run = execute_scenario(scenario_name, override_seed=seed)
        
        # Convert scenario run to dict for embedding
        from .scenario import scenario_run_to_json
        scenario_dict = json.loads(scenario_run_to_json(scenario_run))
        
        # Create bundle
        return CycleTraceBundle(
            cycle_id=cycle_id,
            timestamp=datetime.now().isoformat(),
            mode=mode,
            goal_stub=goal_stub,
            current_cycle_intent=f"Execute {scenario_name} scenario",
            
            # Scenario surfaces
            scenario_run=scenario_dict,
            scenario_name=scenario_name,
            scenario_seed=scenario_run.seed,
            
            # Placeholders
            chosen_action_stub=f"Execute {scenario_name} scenario",
            expected_outcome_stub="Scenario run completes with metrics",
            actual_outcome_stub=f"Scenario completed: {scenario_run.metrics.get('money_delta', 0):.1f} money delta",
            
            next_tension_stub="Compare against baseline or other scenarios",
            founder_review_needed=False,
            
            workspace_health="healthy",
            notes=[f"Scenario {scenario_name} executed with seed {scenario_run.seed}"],
        )
    
    def generate_comparison_cycle(
        self,
        baseline_scenario: str = "baseline_day_0",
        candidate_scenario: str = "baseline_day_0",
        baseline_seed: Optional[int] = None,
        candidate_seed: Optional[int] = None,
        goal_stub: str = "Compare scenario runs",
        mode: CycleMode = CycleMode.REVIEW,
    ) -> CycleTraceBundle:
        """
        Generate a comparison cycle trace.
        
        Args:
            baseline_scenario: Baseline scenario name
            candidate_scenario: Candidate scenario name
            baseline_seed: Optional baseline seed
            candidate_seed: Optional candidate seed
            goal_stub: Short description of cycle goal
            mode: Cycle execution mode
        
        Returns:
            CycleTraceBundle with comparison data
        """
        cycle_id = f"cycle_{mode.value}_cmp_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        # Execute both scenarios
        baseline_run = execute_scenario(baseline_scenario, override_seed=baseline_seed)
        candidate_run = execute_scenario(candidate_scenario, override_seed=candidate_seed)
        
        # Compare scenarios
        comparison = compare_scenarios(baseline_run, candidate_run)
        
        # Convert comparison to dict
        from .scenario_comparison import comparison_to_json
        comparison_dict = json.loads(comparison_to_json(comparison))
        
        # Create bundle
        return CycleTraceBundle(
            cycle_id=cycle_id,
            timestamp=datetime.now().isoformat(),
            mode=mode,
            goal_stub=goal_stub,
            current_cycle_intent=f"Compare {baseline_scenario} vs {candidate_scenario}",
            
            # Comparison surfaces
            comparison_summary=comparison_dict,
            comparison_id=comparison.comparison_id,
            
            # Include scenario references
            scenario_name=baseline_scenario,
            scenario_seed=baseline_run.seed,
            
            chosen_action_stub=f"Compare {baseline_scenario} vs {candidate_scenario}",
            expected_outcome_stub="Structured comparison with metric deltas",
            actual_outcome_stub=f"Comparison generated: {comparison.summary}",
            
            next_tension_stub="Evaluate significance of changes",
            founder_review_needed=any(
                delta.get("significance") == "high" 
                for delta in comparison_dict.get("metric_deltas", [])
            ),
            
            workspace_health="healthy",
            notes=[
                f"Compared {baseline_scenario} (seed {baseline_seed or 'default'}) "
                f"vs {candidate_scenario} (seed {candidate_seed or 'default'})"
            ],
        )
    
    def generate_intervention_validation_cycle(
        self,
        interventions: List[Dict[str, Any]],
        goal_stub: str = "Validate candidate interventions",
        mode: CycleMode = CycleMode.SPECIFY,
    ) -> CycleTraceBundle:
        """
        Generate an intervention validation cycle trace.
        
        Args:
            interventions: List of intervention descriptors
            goal_stub: Short description of cycle goal
            mode: Cycle execution mode
        
        Returns:
            CycleTraceBundle with validation data
        """
        cycle_id = f"cycle_{mode.value}_intval_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        # Validate each intervention
        validation_results = []
        for intervention in interventions:
            result = validate_intervention(intervention)
            # Convert to dict
            from .intervention import validation_to_json
            result_dict = json.loads(validation_to_json(result))
            validation_results.append(result_dict)
        
        # Determine if any require approval
        requires_approval = any(
            result.get("requires_approval", False)
            for result in validation_results
        )
        
        # Count supported vs rejected
        supported_count = sum(1 for r in validation_results if r.get("supported", False))
        rejected_count = len(validation_results) - supported_count
        
        # Create bundle
        return CycleTraceBundle(
            cycle_id=cycle_id,
            timestamp=datetime.now().isoformat(),
            mode=mode,
            goal_stub=goal_stub,
            current_cycle_intent=f"Validate {len(interventions)} candidate interventions",
            
            # Intervention surfaces
            candidate_interventions=interventions,
            validation_results=validation_results,
            
            chosen_action_stub=f"Validate {len(interventions)} interventions",
            expected_outcome_stub="Clear support/rejection with reasons",
            actual_outcome_stub=f"{supported_count} supported, {rejected_count} rejected",
            
            next_tension_stub="Prepare for intervention execution if approved",
            founder_review_needed=requires_approval,
            
            workspace_health="healthy",
            notes=[
                f"Validated {len(interventions)} interventions",
                f"Requires approval: {requires_approval}",
            ],
        )
    
    def generate_pause_cycle(
        self,
        reason: str = "Awaiting founder directive",
        goal_stub: str = "Pause cycle",
    ) -> CycleTraceBundle:
        """
        Generate a pause cycle trace.
        
        Args:
            reason: Reason for pause
            goal_stub: Short description of cycle goal
        
        Returns:
            CycleTraceBundle for pause cycle
        """
        cycle_id = f"cycle_pause_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        return CycleTraceBundle(
            cycle_id=cycle_id,
            timestamp=datetime.now().isoformat(),
            mode=CycleMode.PAUSE,
            goal_stub=goal_stub,
            current_cycle_intent=f"Pause: {reason}",
            
            chosen_action_stub="Pause cycle execution",
            expected_outcome_stub="No action taken, state preserved",
            actual_outcome_stub="Cycle paused successfully",
            
            next_tension_stub=reason,
            founder_review_needed=True,  # Pause requires founder to resume
            
            workspace_health="healthy",
            notes=[f"Pause reason: {reason}"],
        )


def trace_bundle_to_json(bundle: CycleTraceBundle, indent: int = 2) -> str:
    """
    Convert CycleTraceBundle to JSON string.
    
    Args:
        bundle: CycleTraceBundle object
        indent: JSON indentation level
    
    Returns:
        JSON string representation
    """
    # Convert to dict
    data = asdict(bundle)
    
    # Convert enums to strings
    data["mode"] = data["mode"].value
    
    return json.dumps(data, indent=indent)


def generate_example_cycle_trace() -> CycleTraceBundle:
    """
    Generate an example cycle trace for testing and documentation.
    
    Returns:
        Example CycleTraceBundle
    """
    generator = CycleTraceGenerator()
    
    # Create a comprehensive example with multiple surfaces
    bundle = generator.generate_observe_cycle(
        goal_stub="Example observation cycle",
        mode=CycleMode.OBSERVE,
    )
    
    # Add some example interventions
    example_interventions = [
        {
            "intervention_id": "example_int_001",
            "timestamp": datetime.now().isoformat(),
            "intervention_type": "adjust_plan",
            "requested_effect": "Example plan adjustment",
            "parameters": {
                "room_id": "conveyor",
                "adjustment_type": "allocate_workers",
                "worker_count": 5,
            },
        },
        {
            "intervention_id": "example_int_002",
            "timestamp": datetime.now().isoformat(),
            "intervention_type": "switch_policy",
            "requested_effect": "Example policy switch",
            "parameters": {
                "policy_name": "quality",
            },
        },
    ]
    
    # Validate interventions and add to bundle
    validation_results = []
    for intervention in example_interventions:
        result = validate_intervention(intervention)
        from .intervention import validation_to_json
        result_dict = json.loads(validation_to_json(result))
        validation_results.append(result_dict)
    
    bundle.candidate_interventions = example_interventions
    bundle.validation_results = validation_results
    
    # Update bundle with more complete info
    bundle.current_cycle_intent = "Example cycle demonstrating all trace surfaces"
    bundle.next_tension_stub = "Example next tension: choose between supported interventions"
    bundle.founder_review_needed = any(
        result.get("requires_approval", False)
        for result in validation_results
    )
    
    return bundle