"""
Minimal devlog data generator for VESPERCLAW.

This module transforms cycle trace bundles into structured devlog data
with narrative fragments, evidence references, and belief context.

It does NOT generate final formatted devlog (HTML/Markdown).
It produces structured data ready for formatting.
"""

from __future__ import annotations

from dataclasses import dataclass, asdict, field
from typing import Dict, List, Any, Optional, Union
import json
from datetime import datetime
from enum import Enum

from .cycle_trace import CycleTraceBundle, CycleMode
from .persistence import ClawState, BeliefRegistry, Belief, BeliefCategory
from .scenario_comparison import ScenarioComparison
from .intervention import ValidationResult


class NarrativeType(Enum):
    """Types of narrative fragments."""
    OBSERVATION = "observation"
    DECISION = "decision"
    EVIDENCE = "evidence"
    BELIEF = "belief"
    TENSION = "tension"
    OUTCOME = "outcome"
    NEXT_STEP = "next_step"


@dataclass
class NarrativeFragment:
    """A single narrative fragment for devlog."""
    fragment_id: str
    narrative_type: NarrativeType
    text: str
    timestamp: str  # ISO 8601
    confidence: float = 1.0  # 0.0 to 1.0
    evidence_refs: List[str] = field(default_factory=list)
    belief_refs: List[str] = field(default_factory=list)
    cycle_ref: Optional[str] = None


@dataclass
class EvidenceReference:
    """Reference to evidence artifact."""
    ref_id: str
    artifact_type: str  # "snapshot", "scenario", "comparison", "validation", "trace"
    artifact_path: str
    description: str = ""
    significance: str = "medium"  # "high", "medium", "low"


@dataclass
class BeliefContext:
    """Relevant belief context for devlog."""
    belief_id: str
    statement: str
    confidence: float
    category: str
    relevance: str = ""  # Why this belief matters for this cycle


@dataclass
class DevlogData:
    """Structured devlog data ready for formatting."""
    devlog_id: str
    timestamp: str  # ISO 8601
    schema_version: str = "1.0.0"
    
    # Source reference
    cycle_id: str = ""
    cycle_mode: str = ""
    
    # Narrative content
    narrative_fragments: List[NarrativeFragment] = field(default_factory=list)
    evidence_references: List[EvidenceReference] = field(default_factory=list)
    belief_contexts: List[BeliefContext] = field(default_factory=list)
    
    # Structural elements
    title_stub: str = ""
    summary_stub: str = ""
    decision_points: List[str] = field(default_factory=list)
    next_tensions: List[str] = field(default_factory=list)
    
    # Metadata
    founder_review_needed: bool = False
    workspace_health: str = "unknown"
    notes: List[str] = field(default_factory=list)
    
    def __post_init__(self):
        if not self.timestamp:
            self.timestamp = datetime.now().isoformat()


class DevlogDataGenerator:
    """Generates devlog data from cycle traces and persistence."""
    
    def __init__(self, workspace_root: Optional[str] = None):
        """
        Initialize devlog data generator.
        
        Args:
            workspace_root: Root directory for workspace memory storage.
        """
        self.workspace_root = workspace_root
    
    def generate_from_cycle_trace(
        self,
        cycle_trace: CycleTraceBundle,
        claw_state: Optional[ClawState] = None,
        belief_registry: Optional[BeliefRegistry] = None,
    ) -> DevlogData:
        """
        Generate devlog data from a cycle trace bundle.
        
        Args:
            cycle_trace: Cycle trace bundle
            claw_state: Optional Claw state for context
            belief_registry: Optional belief registry for context
        
        Returns:
            DevlogData object
        """
        devlog_id = f"devlog_{cycle_trace.cycle_id}"
        
        # Create base devlog data
        devlog_data = DevlogData(
            devlog_id=devlog_id,
            timestamp=datetime.now().isoformat(),
            cycle_id=cycle_trace.cycle_id,
            cycle_mode=cycle_trace.mode.value,
            title_stub=self._generate_title_stub(cycle_trace),
            summary_stub=self._generate_summary_stub(cycle_trace),
            founder_review_needed=cycle_trace.founder_review_needed,
            workspace_health=cycle_trace.workspace_health,
        )
        
        # Generate narrative fragments
        devlog_data.narrative_fragments.extend(
            self._generate_narrative_fragments(cycle_trace)
        )
        
        # Generate evidence references
        devlog_data.evidence_references.extend(
            self._generate_evidence_references(cycle_trace)
        )
        
        # Generate belief context if available
        if belief_registry:
            devlog_data.belief_contexts.extend(
                self._generate_belief_contexts(cycle_trace, belief_registry)
            )
        
        # Extract decision points
        devlog_data.decision_points.extend(
            self._extract_decision_points(cycle_trace)
        )
        
        # Extract next tensions
        devlog_data.next_tensions.extend(
            self._extract_next_tensions(cycle_trace)
        )
        
        # Add notes
        devlog_data.notes.extend(cycle_trace.notes or [])
        
        return devlog_data
    
    def _generate_title_stub(self, cycle_trace: CycleTraceBundle) -> str:
        """Generate a title stub for the devlog."""
        mode_map = {
            CycleMode.OBSERVE: "Observation",
            CycleMode.SPECIFY: "Specification",
            CycleMode.IMPLEMENT: "Implementation",
            CycleMode.INSPECT: "Inspection",
            CycleMode.SIMULATE: "Simulation",
            CycleMode.REVIEW: "Review",
            CycleMode.ESCALATE: "Escalation",
            CycleMode.PAUSE: "Pause",
        }
        
        mode_str = mode_map.get(cycle_trace.mode, "Cycle")
        return f"{mode_str}: {cycle_trace.goal_stub or 'Unnamed cycle'}"
    
    def _generate_summary_stub(self, cycle_trace: CycleTraceBundle) -> str:
        """Generate a summary stub for the devlog."""
        if cycle_trace.actual_outcome_stub:
            return cycle_trace.actual_outcome_stub
        
        if cycle_trace.expected_outcome_stub:
            return f"Expected: {cycle_trace.expected_outcome_stub}"
        
        return f"{cycle_trace.mode.value.capitalize()} cycle completed"
    
    def _generate_narrative_fragments(
        self,
        cycle_trace: CycleTraceBundle,
    ) -> List[NarrativeFragment]:
        """Generate narrative fragments from cycle trace."""
        fragments = []
        timestamp = datetime.now().isoformat()
        
        # Mode narrative
        fragments.append(NarrativeFragment(
            fragment_id=f"frag_mode_{cycle_trace.cycle_id}",
            narrative_type=NarrativeType.OBSERVATION,
            text=f"Cycle mode: {cycle_trace.mode.value}",
            timestamp=timestamp,
            cycle_ref=cycle_trace.cycle_id,
        ))
        
        # Goal narrative
        if cycle_trace.goal_stub:
            fragments.append(NarrativeFragment(
                fragment_id=f"frag_goal_{cycle_trace.cycle_id}",
                narrative_type=NarrativeType.DECISION,
                text=f"Goal: {cycle_trace.goal_stub}",
                timestamp=timestamp,
                cycle_ref=cycle_trace.cycle_id,
            ))
        
        # Intent narrative
        if cycle_trace.current_cycle_intent:
            fragments.append(NarrativeFragment(
                fragment_id=f"frag_intent_{cycle_trace.cycle_id}",
                narrative_type=NarrativeType.DECISION,
                text=f"Intent: {cycle_trace.current_cycle_intent}",
                timestamp=timestamp,
                cycle_ref=cycle_trace.cycle_id,
            ))
        
        # Observation narrative
        if cycle_trace.observation_ref:
            fragments.append(NarrativeFragment(
                fragment_id=f"frag_obs_{cycle_trace.cycle_id}",
                narrative_type=NarrativeType.EVIDENCE,
                text=f"Observation captured: {cycle_trace.observation_ref}",
                timestamp=timestamp,
                cycle_ref=cycle_trace.cycle_id,
                evidence_refs=[cycle_trace.observation_ref],
            ))
        
        # Scenario narrative
        if cycle_trace.scenario_ref:
            fragments.append(NarrativeFragment(
                fragment_id=f"frag_scenario_{cycle_trace.cycle_id}",
                narrative_type=NarrativeType.EVIDENCE,
                text=f"Scenario executed: {cycle_trace.scenario_ref}",
                timestamp=timestamp,
                cycle_ref=cycle_trace.cycle_id,
                evidence_refs=[cycle_trace.scenario_ref],
            ))
        
        # Comparison narrative
        if cycle_trace.comparison_ref:
            fragments.append(NarrativeFragment(
                fragment_id=f"frag_compare_{cycle_trace.cycle_id}",
                narrative_type=NarrativeType.EVIDENCE,
                text=f"Comparison performed: {cycle_trace.comparison_ref}",
                timestamp=timestamp,
                cycle_ref=cycle_trace.cycle_id,
                evidence_refs=[cycle_trace.comparison_ref],
            ))
        
        # Intervention narrative
        if cycle_trace.candidate_interventions:
            count = len(cycle_trace.candidate_interventions)
            fragments.append(NarrativeFragment(
                fragment_id=f"frag_interventions_{cycle_trace.cycle_id}",
                narrative_type=NarrativeType.DECISION,
                text=f"Evaluated {count} candidate intervention(s)",
                timestamp=timestamp,
                cycle_ref=cycle_trace.cycle_id,
            ))
        
        # Outcome narrative
        if cycle_trace.actual_outcome_stub:
            fragments.append(NarrativeFragment(
                fragment_id=f"frag_outcome_{cycle_trace.cycle_id}",
                narrative_type=NarrativeType.OUTCOME,
                text=f"Outcome: {cycle_trace.actual_outcome_stub}",
                timestamp=timestamp,
                cycle_ref=cycle_trace.cycle_id,
            ))
        
        # Next tension narrative
        if cycle_trace.next_tension_stub:
            fragments.append(NarrativeFragment(
                fragment_id=f"frag_tension_{cycle_trace.cycle_id}",
                narrative_type=NarrativeType.TENSION,
                text=f"Next tension: {cycle_trace.next_tension_stub}",
                timestamp=timestamp,
                cycle_ref=cycle_trace.cycle_id,
            ))
        
        return fragments
    
    def _generate_evidence_references(
        self,
        cycle_trace: CycleTraceBundle,
    ) -> List[EvidenceReference]:
        """Generate evidence references from cycle trace."""
        references = []
        
        # Observation reference
        if cycle_trace.observation_ref:
            references.append(EvidenceReference(
                ref_id=cycle_trace.observation_ref,
                artifact_type="snapshot",
                artifact_path=f"traces/{cycle_trace.observation_ref}.json",
                description="Observation snapshot",
                significance="high",
            ))
        
        # Scenario reference
        if cycle_trace.scenario_ref:
            references.append(EvidenceReference(
                ref_id=cycle_trace.scenario_ref,
                artifact_type="scenario",
                artifact_path=f"traces/{cycle_trace.scenario_ref}.json",
                description="Scenario execution result",
                significance="medium",
            ))
        
        # Comparison reference
        if cycle_trace.comparison_ref:
            references.append(EvidenceReference(
                ref_id=cycle_trace.comparison_ref,
                artifact_type="comparison",
                artifact_path=f"traces/{cycle_trace.comparison_ref}.json",
                description="Scenario comparison",
                significance="medium",
            ))
        
        # Intervention validation references
        if cycle_trace.validation_results:
            for i, validation in enumerate(cycle_trace.validation_results):
                if isinstance(validation, dict) and "intervention_id" in validation:
                    ref_id = validation.get("intervention_id", f"validation_{i}")
                    references.append(EvidenceReference(
                        ref_id=ref_id,
                        artifact_type="validation",
                        artifact_path=f"traces/{ref_id}_validation.json",
                        description="Intervention validation result",
                        significance="high" if validation.get("requires_approval") else "medium",
                    ))
        
        # Cycle trace itself as evidence
        references.append(EvidenceReference(
            ref_id=cycle_trace.cycle_id,
            artifact_type="trace",
            artifact_path=f"traces/{cycle_trace.cycle_id}.json",
            description="Complete cycle trace bundle",
            significance="high",
        ))
        
        return references
    
    def _generate_belief_contexts(
        self,
        cycle_trace: CycleTraceBundle,
        belief_registry: BeliefRegistry,
    ) -> List[BeliefContext]:
        """Generate relevant belief contexts."""
        contexts = []
        
        # Get high-confidence beliefs
        high_conf_beliefs = [
            b for b in belief_registry.beliefs.values()
            if b.confidence >= 0.7 and b.status.value == "active"
        ]
        
        # Limit to top 3 most relevant beliefs
        for belief in high_conf_beliefs[:3]:
            # Determine relevance based on cycle mode
            relevance = self._determine_belief_relevance(belief, cycle_trace)
            
            contexts.append(BeliefContext(
                belief_id=belief.belief_id,
                statement=belief.statement,
                confidence=belief.confidence,
                category=belief.category.value,
                relevance=relevance,
            ))
        
        return contexts
    
    def _determine_belief_relevance(
        self,
        belief: Belief,
        cycle_trace: CycleTraceBundle,
    ) -> str:
        """Determine why a belief is relevant for this cycle."""
        if belief.category == BeliefCategory.SIMULATION:
            return "Informs simulation understanding and expectations"
        elif belief.category == BeliefCategory.INTERVENTION:
            return "Guides intervention evaluation and risk assessment"
        elif belief.category == BeliefCategory.FOUNDER:
            return "Shapes founder alignment and approval expectations"
        elif belief.category == BeliefCategory.SYSTEM:
            return "Affects system integration and capability assessment"
        else:
            return "General context for cycle decisions"
    
    def _extract_decision_points(
        self,
        cycle_trace: CycleTraceBundle,
    ) -> List[str]:
        """Extract decision points from cycle trace."""
        decisions = []
        
        # Mode decision
        decisions.append(f"Chose {cycle_trace.mode.value} mode")
        
        # Goal decision
        if cycle_trace.goal_stub:
            decisions.append(f"Set goal: {cycle_trace.goal_stub}")
        
        # Intervention decisions
        if cycle_trace.candidate_interventions:
            decisions.append(f"Evaluated {len(cycle_trace.candidate_interventions)} interventions")
        
        # Action decision
        if cycle_trace.chosen_action_stub:
            decisions.append(f"Chosen action: {cycle_trace.chosen_action_stub}")
        
        return decisions
    
    def _extract_next_tensions(
        self,
        cycle_trace: CycleTraceBundle,
    ) -> List[str]:
        """Extract next tensions from cycle trace."""
        tensions = []
        
        if cycle_trace.next_tension_stub:
            tensions.append(cycle_trace.next_tension_stub)
        
        # Add founder review tension if needed
        if cycle_trace.founder_review_needed:
            tensions.append("Founder review required before next action")
        
        # Add workspace health tension if not healthy
        if cycle_trace.workspace_health != "healthy":
            tensions.append(f"Workspace health: {cycle_trace.workspace_health}")
        
        return tensions
    
    # --- Serialization helpers ---
    
    def devlog_data_to_json(
        self,
        devlog_data: DevlogData,
        indent: Optional[int] = 2,
    ) -> str:
        """Serialize DevlogData to JSON string."""
        # Convert to dict, handling enums
        data_dict = asdict(devlog_data)
        # Convert enums to their values
        return json.dumps(data_dict, indent=indent, default=self._json_default)
    
    def _json_default(self, obj):
        """JSON serializer for objects not serializable by default."""
        if isinstance(obj, Enum):
            return obj.value
        raise TypeError(f"Object of type {type(obj).__name__} is not JSON serializable")
    
    def save_devlog_data(
        self,
        devlog_data: DevlogData,
        filename: Optional[str] = None,
    ) -> str:
        """
        Save devlog data to file.
        
        Args:
            devlog_data: DevlogData object
            filename: Optional filename (defaults to devlog_id.json)
        
        Returns:
            Path to saved file
        """
        if not filename:
            filename = f"{devlog_data.devlog_id}.json"
        
        json_str = self.devlog_data_to_json(devlog_data)
        
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(json_str)
        
        return filename


# --- Factory function for example creation ---

def generate_example_devlog_data() -> DevlogData:
    """Generate example devlog data for testing and documentation."""
    from .cycle_trace import generate_example_cycle_trace
    from .persistence import create_example_belief_registry
    
    # Create example cycle trace
    cycle_trace = generate_example_cycle_trace()
    
    # Create example belief registry
    belief_registry = create_example_belief_registry()
    
    # Generate devlog data
    generator = DevlogDataGenerator()
    devlog_data = generator.generate_from_cycle_trace(
        cycle_trace=cycle_trace,
        belief_registry=belief_registry,
    )
    
    return devlog_data