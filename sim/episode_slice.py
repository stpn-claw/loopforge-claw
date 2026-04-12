"""
Minimal founder-triggered Episode Harness slice for Act II.

This module implements a single narrow execution path:
- Load named scenario
- Run baseline
- Validate plan adjustment (room worker allocation)
- Apply adjustment to fresh scenario inputs
- Rerun scenario
- Return structured comparison

No belief updates, no episode packets, no reflection yet.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
import json
from datetime import datetime

from .scenario_registry import execute_scenario, get_scenario
from .scenario_comparison import compare_scenarios, ScenarioComparison
from .intervention import validate_intervention, ValidationResult, InterventionType
from .scenario import ScenarioRun, scenario_from_json


@dataclass
class EpisodeSliceResult:
    """Result of a single episode slice execution."""
    episode_id: str
    scenario_name: str
    timestamp: str = None  # ISO 8601, optional with default
    
    # Baseline execution
    baseline_run: Optional[ScenarioRun] = None
    baseline_valid: bool = False
    
    # Intervention validation
    candidate_intervention: Optional[Dict[str, Any]] = None
    validation_result: Optional[ValidationResult] = None
    intervention_validated: bool = False
    
    # Intervention execution
    intervention_run: Optional[ScenarioRun] = None
    intervention_executed: bool = False
    
    # Comparison
    comparison: Optional[ScenarioComparison] = None
    
    # Errors
    error_message: Optional[str] = None
    error_type: Optional[str] = None
    
    # Integrity verification
    baseline_inputs_preserved: bool = False
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now().isoformat()


def run_episode_slice(
    scenario_name: str,
    intervention_data: Dict[str, Any],
    *,  # Keyword-only arguments after this
    approved: bool = False,
) -> EpisodeSliceResult:
    """
    Execute one narrow episode slice: baseline → validation → execution → rerun → comparison.
    
    Args:
        scenario_name: Name of scenario from registry
        intervention_data: Plan adjustment intervention data
        approved: Whether the intervention has founder approval (default: False)
        
    Returns:
        EpisodeSliceResult with structured comparison data
    """
    episode_id = f"episode_slice_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    result = EpisodeSliceResult(
        episode_id=episode_id,
        scenario_name=scenario_name,
    )
    
    try:
        # 1. Get scenario descriptor
        scenario_descriptor = get_scenario(scenario_name)
        if not scenario_descriptor:
            result.error_message = f"Scenario '{scenario_name}' not found in registry"
            result.error_type = "scenario_not_found"
            return result
        
        # 2. Run baseline
        baseline_run = execute_scenario(scenario_name)
        result.baseline_run = baseline_run
        result.baseline_valid = True
        
        # Capture baseline inputs for integrity verification
        baseline_inputs_snapshot = _capture_inputs_snapshot(baseline_run)
        
        # 3. Validate intervention
        validation_result = validate_intervention(intervention_data)
        result.validation_result = validation_result
        result.candidate_intervention = intervention_data
        
        if not validation_result.supported:
            result.error_message = f"Intervention validation failed: {validation_result.rejection_reasons}"
            result.error_type = "validation_failed"
            return result
        
        if validation_result.requires_approval and not approved:
            result.error_message = "Intervention requires founder approval (R2+)"
            result.error_type = "approval_required"
            return result
        
        result.intervention_validated = True
        
        # 4. Apply adjustment to fresh scenario inputs
        plan_modifications = _create_plan_modifications(intervention_data)
        if not plan_modifications:
            result.error_message = "Failed to create plan modifications from intervention"
            result.error_type = "adjustment_failed"
            return result
        
        # 5. Rerun with modified inputs
        from .scenario_registry import execute_scenario_with_modified_plan
        intervention_run = execute_scenario_with_modified_plan(
            scenario_name,
            plan_modifications,
        )
        result.intervention_run = intervention_run
        result.intervention_executed = True
        
        # 6. Compare baseline vs intervention
        comparison = compare_scenarios(baseline_run, intervention_run)
        result.comparison = comparison
        
        # 7. Verify baseline inputs preserved
        result.baseline_inputs_preserved = _verify_inputs_integrity(
            baseline_run, baseline_inputs_snapshot
        )
        
    except Exception as e:
        result.error_message = f"Episode slice execution failed: {str(e)}"
        result.error_type = "execution_error"
        # Preserve any partial results
        if not result.baseline_run:
            result.baseline_valid = False
    
    return result


def update_beliefs_from_episode(
    episode_result: EpisodeSliceResult,
    belief_registry,
    topic_key: Optional[str] = None
):
    """
    Update beliefs from episode results (Patch B hook).
    
    This is the conservative belief update hook that connects
    episode outcomes to VESPERCLAW's belief system with hard caps
    on confidence changes.
    
    Args:
        episode_result: Episode slice result
        belief_registry: BeliefRegistry instance
        topic_key: Optional specific topic key for belief matching
    
    Returns:
        BeliefUpdateSummary with updates or no-update reason
    """
    # Import here to avoid circular import
    from .belief_update import BeliefUpdateHook
    hook = BeliefUpdateHook(belief_registry)
    return hook.update_beliefs_from_episode(episode_result, topic_key)


def generate_episode_packet(
    episode_result: EpisodeSliceResult,
    belief_summary,
    what_next: str = "",
    save_to_memory: bool = True,
    save_example: bool = False
):
    """
    Generate founder-facing episode packet (Patch C hook).
    
    This thin integration hook connects to the episode packet generator
    to create readable markdown artifacts from completed episodes.
    
    Args:
        episode_result: Episode slice results
        belief_summary: BeliefUpdateSummary from update_beliefs_from_episode
        what_next: Brief evidence-tethered next step suggestion
        save_to_memory: Save to workspace memory directory
        save_example: Save example to traces directory
    
    Returns:
        EpisodePacket with markdown content
    """
    # Import here to avoid circular import
    from .episode_packet import generate_episode_packet as _generate_packet
    return _generate_packet(
        episode_result,
        belief_summary,
        what_next,
        save_to_memory,
        save_example
    )


def _capture_inputs_snapshot(scenario_run: ScenarioRun) -> Dict[str, Any]:
    """Capture snapshot of scenario inputs for integrity verification."""
    # Convert to JSON and back to get a clean copy
    from .scenario import scenario_run_to_json
    json_str = scenario_run_to_json(scenario_run)
    data = json.loads(json_str)
    
    # Extract inputs section
    return {
        "inputs": data.get("inputs", {}),
        "scenario_id": data.get("scenario_id", ""),
        "seed": data.get("seed", 0),
    }


def _verify_inputs_integrity(
    scenario_run: ScenarioRun,
    original_snapshot: Dict[str, Any],
) -> bool:
    """Verify that scenario inputs remain unchanged after intervention execution."""
    current_snapshot = _capture_inputs_snapshot(scenario_run)
    
    # Compare key fields
    return (
        current_snapshot["inputs"] == original_snapshot["inputs"] and
        current_snapshot["scenario_id"] == original_snapshot["scenario_id"] and
        current_snapshot["seed"] == original_snapshot["seed"]
    )


def _create_plan_modifications(intervention_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """
    Create plan modifications dictionary from intervention data.
    
    Returns modifications to apply to plan template, or None if invalid.
    """
    try:
        # Extract adjustment parameters
        room_id = intervention_data.get("parameters", {}).get("room_id")
        worker_count = intervention_data.get("parameters", {}).get("worker_count")
        
        if not room_id or worker_count is None:
            return None
        
        # Create modifications for workers_allocated
        modifications = {
            "workers_allocated": {
                room_id: worker_count
            }
        }
        
        return modifications
        
    except Exception as e:
        print(f"Error creating plan modifications: {e}")
        return None


# --- Example generation for testing ---

def generate_example_episode_slice() -> EpisodeSliceResult:
    """Generate example episode slice result for testing and documentation."""
    from .scenario_registry import get_scenario
    from .intervention_helper import create_plan_adjustment_intervention
    
    # Example intervention: adjust worker allocation in "security" room
    intervention_data = create_plan_adjustment_intervention(
        room_id="security",
        worker_count=3,
        rationale="Test plan adjustment execution",
    )
    
    # Run episode slice with baseline scenario
    result = run_episode_slice(
        scenario_name="baseline_day_0",
        intervention_data=intervention_data,
        approved=True,  # Example assumes approval for demonstration
    )
    
    return result