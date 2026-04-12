"""
VESPERCLAW episode packet generator for Act II.
Patch C: Founder-facing readable packaging of completed episodes.
"""

from dataclasses import dataclass, field
from typing import Dict, Any, Optional, List
import json
from datetime import datetime
import os

from .episode_slice import EpisodeSliceResult
from .belief_update import BeliefUpdateSummary


@dataclass
class EpisodePacket:
    """Founder-facing episode packet with markdown formatting."""
    
    episode_id: str
    timestamp: str
    scenario_name: str
    
    # Intervention details
    intervention_type: Optional[str] = None
    intervention_params: Optional[Dict[str, Any]] = None
    validation_result: Optional[str] = None
    risk_class: Optional[str] = None
    
    # Execution results
    baseline_summary: Optional[Dict[str, Any]] = None
    intervention_summary: Optional[Dict[str, Any]] = None
    
    # Comparison
    comparison_summary: Optional[Dict[str, Any]] = None
    overall_direction: Optional[str] = None
    significant_changes: List[Dict[str, Any]] = field(default_factory=list)
    
    # Belief updates
    belief_outcome: str = "no-update"  # "updated", "created", "no-update"
    belief_details: Optional[Dict[str, Any]] = None
    no_update_reason: Optional[str] = None
    
    # Reflection hook
    what_next: str = ""
    
    def to_markdown(self) -> str:
        """Convert packet to founder-readable markdown."""
        lines = []
        
        # Header
        lines.append(f"# Episode: {self.episode_id}")
        lines.append(f"**Timestamp**: {self.timestamp}")
        lines.append(f"**Scenario**: {self.scenario_name}")
        lines.append("")
        
        # Intervention
        lines.append("## Intervention")
        if self.intervention_type:
            lines.append(f"- **Type**: {self.intervention_type}")
        if self.intervention_params:
            params_str = ", ".join(f"{k}: {v}" for k, v in self.intervention_params.items())
            lines.append(f"- **Parameters**: {params_str}")
        if self.validation_result:
            lines.append(f"- **Validation**: {self.validation_result}")
        if self.risk_class:
            lines.append(f"- **Risk Class**: {self.risk_class}")
        lines.append("")
        
        # Execution Results
        lines.append("## Execution Results")
        if self.baseline_summary:
            lines.append("**Baseline**:")
            for key, value in self.baseline_summary.items():
                lines.append(f"- {key}: {value}")
            lines.append("")
        
        if self.intervention_summary:
            lines.append("**Intervention Run**:")
            for key, value in self.intervention_summary.items():
                lines.append(f"- {key}: {value}")
            lines.append("")
        
        # Comparison
        lines.append("## Comparison")
        if self.overall_direction:
            lines.append(f"**Overall Direction**: {self.overall_direction}")
        
        if self.significant_changes:
            lines.append("**Significant Changes**:")
            for change in self.significant_changes:
                metric = change.get("metric", "unknown")
                delta = change.get("delta_percent", 0)
                significance = change.get("significance", "unknown")
                lines.append(f"- {metric}: {delta:.1f}% ({significance})")
        lines.append("")
        
        # Belief Updates
        lines.append("## Belief Updates")
        lines.append(f"**Outcome**: {self.belief_outcome}")
        lines.append("")
        
        if self.belief_outcome == "updated" and self.belief_details:
            lines.append(f"**Updated Belief**: {self.belief_details.get('statement', 'Unknown')}")
            lines.append(f"- Old confidence: {self.belief_details.get('old_confidence', 0):.2f}")
            lines.append(f"- New confidence: {self.belief_details.get('new_confidence', 0):.2f}")
            lines.append(f"- Delta: {self.belief_details.get('delta', 0):+.2f}")
            evidence = self.belief_details.get('evidence', 'No evidence provided')
            lines.append(f"- Evidence: {evidence}")
        
        elif self.belief_outcome == "created" and self.belief_details:
            lines.append(f"**New Belief**: {self.belief_details.get('statement', 'Unknown')}")
            lines.append(f"- Initial confidence: {self.belief_details.get('confidence', 0):.2f}")
            evidence = self.belief_details.get('evidence', 'No evidence provided')
            lines.append(f"- Evidence: {evidence}")
        
        elif self.belief_outcome == "no-update":
            lines.append("**No belief updates from this episode**")
            lines.append("")
            if self.no_update_reason:
                lines.append(f"**Reason**: {self.no_update_reason}")
                lines.append("- Evidence too weak or ambiguous")
                lines.append("- No significant changes detected")
                lines.append("- Could not infer appropriate topic key")
                lines.append("- Confidence delta below meaningful threshold")
        lines.append("")
        
        # What Next
        if self.what_next:
            lines.append("## What Next")
            lines.append(self.what_next)
        
        return "\n".join(lines)
    
    def save_to_memory(self, memory_dir: str = "memory/episodes") -> str:
        """Save packet to workspace memory directory."""
        os.makedirs(memory_dir, exist_ok=True)
        filepath = os.path.join(memory_dir, f"{self.episode_id}.md")
        
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(self.to_markdown())
        
        return filepath
    
    def save_example(self, traces_dir: str = "traces") -> str:
        """Save example packet to traces directory."""
        os.makedirs(traces_dir, exist_ok=True)
        filepath = os.path.join(traces_dir, f"{self.episode_id}_episode-packet_example.md")
        
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(self.to_markdown())
        
        return filepath


def create_episode_packet(
    episode_result: EpisodeSliceResult,
    belief_summary: BeliefUpdateSummary,
    what_next: str = ""
) -> EpisodePacket:
    """
    Create founder-facing episode packet from episode results and belief updates.
    
    Args:
        episode_result: Episode slice execution results (Patch A)
        belief_summary: Belief update summary (Patch B)
        what_next: Brief evidence-tethered next step suggestion
    
    Returns:
        EpisodePacket ready for markdown formatting and storage
    """
    # Extract intervention details
    intervention_type = None
    intervention_params = None
    validation_result = None
    risk_class = None
    
    if episode_result.candidate_intervention:
        intervention_type = episode_result.candidate_intervention.get("intervention_type")
        intervention_params = episode_result.candidate_intervention.get("parameters", {})
    
    if episode_result.validation_result:
        validation_result = "Accepted" if episode_result.validation_result.supported else "Rejected"
        risk_class = episode_result.validation_result.risk_class.value if episode_result.validation_result.risk_class else None
    
    # Extract baseline and intervention summaries
    baseline_summary = {}
    intervention_summary = {}
    
    if episode_result.baseline_run and hasattr(episode_result.baseline_run, 'summary'):
        baseline_summary = episode_result.baseline_run.summary
    
    if episode_result.intervention_run and hasattr(episode_result.intervention_run, 'summary'):
        intervention_summary = episode_result.intervention_run.summary
    
    # Extract comparison details
    comparison_summary = {}
    overall_direction = None
    significant_changes = []
    
    if episode_result.comparison:
        comparison_summary = {
            "has_comparison": True,
            "metric_count": len(episode_result.comparison.metric_deltas) if hasattr(episode_result.comparison, 'metric_deltas') else 0
        }
        
        if hasattr(episode_result.comparison, 'overall_direction'):
            overall_direction = episode_result.comparison.overall_direction.value
        
        if hasattr(episode_result.comparison, 'metric_deltas'):
            for delta in episode_result.comparison.metric_deltas:
                if delta.significance in ["high", "medium"]:
                    significant_changes.append({
                        "metric": delta.metric_name,
                        "delta_percent": delta.delta_percent,
                        "significance": delta.significance
                    })
    
    # Determine belief outcome and details
    belief_outcome = "no-update"
    belief_details = None
    no_update_reason = belief_summary.no_update_reason
    
    if belief_summary.updates_applied:
        belief_outcome = "updated"
        if belief_summary.updates_applied:
            update = belief_summary.updates_applied[0]
            belief_details = {
                "statement": "Unknown belief",
                "old_confidence": update.old_confidence,
                "new_confidence": update.new_confidence,
                "delta": update.new_confidence - update.old_confidence,
                "evidence": update.reason
            }
            # Try to find the updated belief
            if belief_summary.beliefs_updated:
                belief = belief_summary.beliefs_updated[0]
                belief_details["statement"] = belief.statement
    
    elif belief_summary.beliefs_created:
        belief_outcome = "created"
        if belief_summary.beliefs_created:
            belief = belief_summary.beliefs_created[0]
            belief_details = {
                "statement": belief.statement,
                "confidence": belief.confidence,
                "evidence": f"Episode {episode_result.episode_id} evidence"
            }
    
    # Create packet
    packet = EpisodePacket(
        episode_id=episode_result.episode_id,
        timestamp=episode_result.timestamp or datetime.now().isoformat(),
        scenario_name=episode_result.scenario_name,
        intervention_type=intervention_type,
        intervention_params=intervention_params,
        validation_result=validation_result,
        risk_class=risk_class,
        baseline_summary=baseline_summary,
        intervention_summary=intervention_summary,
        comparison_summary=comparison_summary,
        overall_direction=overall_direction,
        significant_changes=significant_changes,
        belief_outcome=belief_outcome,
        belief_details=belief_details,
        no_update_reason=no_update_reason,
        what_next=what_next
    )
    
    return packet


def generate_episode_packet(
    episode_result: EpisodeSliceResult,
    belief_summary: BeliefUpdateSummary,
    what_next: str = "",
    save_to_memory: bool = True,
    save_example: bool = False
) -> EpisodePacket:
    """
    Generate and optionally save episode packet.
    
    Args:
        episode_result: Episode slice results
        belief_summary: Belief update summary
        what_next: Brief next step suggestion
        save_to_memory: Save to workspace memory directory
        save_example: Save example to traces directory
    
    Returns:
        Generated EpisodePacket
    """
    packet = create_episode_packet(episode_result, belief_summary, what_next)
    
    if save_to_memory:
        packet.save_to_memory()
    
    if save_example:
        packet.save_example()
    
    return packet