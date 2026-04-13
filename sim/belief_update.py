"""
VESPERCLAW belief update hook for episode results.
Patch B: Conservative, evidence-linked belief updates from episode slice outcomes.
"""

from typing import Optional, List, Dict, Any
from dataclasses import dataclass, field
import json
from datetime import datetime

from .persistence import BeliefRegistry, Belief, BeliefUpdate, BeliefCategory, BeliefStatus
from .episode_slice import EpisodeSliceResult
from .scenario_comparison import ChangeDirection, MetricDelta


@dataclass
class BeliefUpdateSummary:
    """Summary of belief updates from an episode."""
    episode_id: str
    scenario_name: str
    updates_applied: List[BeliefUpdate] = field(default_factory=list)
    beliefs_created: List[Belief] = field(default_factory=list)
    beliefs_updated: List[Belief] = field(default_factory=list)
    no_update_reason: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "episode_id": self.episode_id,
            "scenario_name": self.scenario_name,
            "updates_applied": [u.to_dict() for u in self.updates_applied],
            "beliefs_created": [b.to_dict() for b in self.beliefs_created],
            "beliefs_updated": [b.to_dict() for b in self.beliefs_updated],
            "no_update_reason": self.no_update_reason,
            "timestamp": datetime.now().isoformat()
        }


class BeliefUpdateHook:
    """Conservative belief update hook for episode results."""
    
    # Hard caps as per Patch B constraints
    MAX_CONFIDENCE_DELTA = 0.2
    MAX_NEW_BELIEF_CONFIDENCE = 0.7
    
    # Topic keys for matching (small controlled set)
    TOPIC_KEYS = {
        "worker_allocation_effect_on_output": "Effect of worker allocation changes on production output",
        "security_staffing_effect_on_chaos": "Effect of security staffing on chaos levels",
        "allocation_shift_effect_on_worker_loss": "Effect of allocation shifts on worker loss rates",
        "plan_adjustment_effect_on_efficiency": "Effect of plan adjustments on overall efficiency"
    }
    
    def __init__(self, belief_registry: BeliefRegistry):
        self.belief_registry = belief_registry
    
    def update_beliefs_from_episode(
        self, 
        episode_result: EpisodeSliceResult,
        topic_key: Optional[str] = None
    ) -> BeliefUpdateSummary:
        """
        Create conservative belief updates from episode results.
        
        Args:
            episode_result: Episode slice result with comparison
            topic_key: Optional specific topic key to match/update
        
        Returns:
            BeliefUpdateSummary with updates or no-update reason
        """
        summary = BeliefUpdateSummary(
            episode_id=episode_result.episode_id,
            scenario_name=episode_result.scenario_name
        )
        
        # Check if episode has valid comparison
        if not episode_result.comparison:
            summary.no_update_reason = "No comparison available"
            return summary
        
        # Check if comparison has significant changes
        if not self._has_significant_changes(episode_result.comparison):
            summary.no_update_reason = "No significant changes detected"
            return summary
        
        # Determine topic key if not provided
        if not topic_key:
            topic_key = self._infer_topic_key(episode_result)
            if not topic_key:
                summary.no_update_reason = "Could not infer appropriate topic key"
                return summary
        
        # Find matching belief
        matching_belief = self._find_matching_belief(topic_key)
        
        if matching_belief:
            # Update existing belief
            update = self._create_update_for_existing_belief(
                matching_belief, episode_result, topic_key
            )
            if update:
                # Add to registry update history
                self.belief_registry.update_history.append(update)
                summary.updates_applied.append(update)
                summary.beliefs_updated.append(matching_belief)
            else:
                summary.no_update_reason = "Insufficient evidence for belief update"
        else:
            # Create new tentative belief
            new_belief = self._create_new_tentative_belief(
                episode_result, topic_key
            )
            if new_belief:
                # Add to registry
                self.belief_registry.beliefs[new_belief.belief_id] = new_belief
                summary.beliefs_created.append(new_belief)
            else:
                summary.no_update_reason = "Insufficient evidence for new belief creation"
        
        return summary
    
    def _has_significant_changes(self, comparison) -> bool:
        """Check if comparison has at least one significant change."""
        if not hasattr(comparison, 'metric_deltas'):
            return False
        
        for delta in comparison.metric_deltas:
            if delta.significance in ['high', 'medium']:
                return True
        return False
    
    def _infer_topic_key(self, episode_result: EpisodeSliceResult) -> Optional[str]:
        """Infer appropriate topic key from episode context."""
        # Simple inference based on scenario name and intervention type
        scenario_lower = episode_result.scenario_name.lower()
        
        if 'worker' in scenario_lower or 'production' in scenario_lower or 'allocation' in scenario_lower:
            return "worker_allocation_effect_on_output"
        elif 'security' in scenario_lower or 'chaos' in scenario_lower:
            return "security_staffing_effect_on_chaos"
        elif 'plan' in scenario_lower or 'adjustment' in scenario_lower:
            return "plan_adjustment_effect_on_efficiency"
        
        # Fallback: default to worker allocation if we have output_value metric
        if hasattr(episode_result.comparison, 'metric_deltas'):
            for delta in episode_result.comparison.metric_deltas:
                if 'output' in delta.metric_name.lower():
                    return "worker_allocation_effect_on_output"
        
        return None
    
    def _find_matching_belief(self, topic_key: str) -> Optional[Belief]:
        """Find belief matching the topic key."""
        # Look for beliefs with statement containing topic key or matching topic
        for belief in self.belief_registry.beliefs.values():
            # Simple matching: check if statement contains topic key words
            if topic_key in belief.statement.lower():
                return belief
            # Check if we can extract topic from statement
            for key in self.TOPIC_KEYS:
                if key in belief.statement.lower():
                    return belief
        return None
    
    def _create_update_for_existing_belief(
        self,
        belief: Belief,
        episode_result: EpisodeSliceResult,
        topic_key: str
    ) -> Optional[BeliefUpdate]:
        """Create bounded update for existing belief."""
        # Calculate confidence delta based on evidence strength
        confidence_delta = self._calculate_confidence_delta(episode_result.comparison)
        
        # Apply hard cap
        confidence_delta = max(min(confidence_delta, self.MAX_CONFIDENCE_DELTA), -self.MAX_CONFIDENCE_DELTA)
        
        # Check if delta is meaningful (at least 0.05)
        if abs(confidence_delta) < 0.05:
            return None
        
        # Create evidence description
        evidence_text = self._create_evidence_text(episode_result)
        
        # Create update
        update_id = f"update_{belief.belief_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        update = BeliefUpdate(
            update_id=update_id,
            timestamp=datetime.now().isoformat(),
            belief_id=belief.belief_id,
            old_confidence=belief.confidence,
            new_confidence=max(0.1, min(0.9, belief.confidence + confidence_delta)),
            reason=f"Episode {episode_result.episode_id} provided evidence: {evidence_text}",
            evidence_refs=[f"episode:{episode_result.episode_id}"]
        )
        
        # Add to registry update history
        self.belief_registry.update_history.append(update)
        
        # Update belief confidence
        belief.confidence = update.new_confidence
        belief.updated_at = datetime.now().isoformat()
        
        return update
    
    def _create_new_tentative_belief(
        self,
        episode_result: EpisodeSliceResult,
        topic_key: str
    ) -> Optional[Belief]:
        """Create new tentative belief with capped confidence."""
        # Calculate base confidence from evidence strength
        base_confidence = self._calculate_base_confidence(episode_result.comparison)
        
        # Apply hard cap for new beliefs
        confidence = min(base_confidence, self.MAX_NEW_BELIEF_CONFIDENCE)
        
        # Check if confidence is meaningful (at least 0.3)
        if confidence < 0.3:
            return None
        
        # Create evidence description
        evidence_text = self._create_evidence_text(episode_result)
        
        # Create new belief
        belief_id = f"belief_{topic_key}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        belief = Belief(
            belief_id=belief_id,
            statement=self.TOPIC_KEYS.get(topic_key, f"Unknown topic: {topic_key}"),
            confidence=confidence,
            category=BeliefCategory.SIMULATION,
            status=BeliefStatus.ACTIVE,
            supporting_evidence=[f"episode:{episode_result.episode_id}"],
            origin=f"episode:{episode_result.episode_id}"
        )
        
        # Add to registry
        self.belief_registry.beliefs[belief_id] = belief
        
        return belief
    
    def _calculate_confidence_delta(self, comparison) -> float:
        """Calculate confidence delta based on comparison significance."""
        if not hasattr(comparison, 'metric_deltas'):
            return 0.0
        
        # Simple scoring: high significance = 0.15-0.2, medium = 0.05-0.1, low = 0-0.05
        total_score = 0.0
        for delta in comparison.metric_deltas:
            if delta.significance == 'high':
                total_score += 0.15
            elif delta.significance == 'medium':
                total_score += 0.075
            elif delta.significance == 'low':
                total_score += 0.025
        
        # Average and cap
        if comparison.metric_deltas:
            avg_score = total_score / len(comparison.metric_deltas)
            # Apply direction based on overall change
            if hasattr(comparison, 'overall_direction'):
                if comparison.overall_direction == ChangeDirection.DECREASE:
                    avg_score = -avg_score
            return avg_score
        
        return 0.0
    
    def _calculate_base_confidence(self, comparison) -> float:
        """Calculate base confidence for new belief."""
        delta = self._calculate_confidence_delta(comparison)
        # Start at 0.5 ± delta, capped
        return max(0.1, min(0.9, 0.5 + delta))
    
    def _create_evidence_text(self, episode_result: EpisodeSliceResult) -> str:
        """Create concise evidence description."""
        if not episode_result.comparison or not hasattr(episode_result.comparison, 'metric_deltas'):
            return "No comparison metrics available"
        
        # Get top significant metric
        significant_metrics = [
            d for d in episode_result.comparison.metric_deltas 
            if d.significance in ['high', 'medium']
        ]
        
        if not significant_metrics:
            return "No significant metric changes"
        
        top_metric = significant_metrics[0]
        return f"{top_metric.metric_name}: {top_metric.delta_percent:.1f}% ({top_metric.significance})"
    
    def _get_comparison_summary(self, comparison) -> Dict[str, Any]:
        """Get summary of comparison for evidence record."""
        if not comparison:
            return {}
        
        summary = {
            "has_comparison": True,
            "overall_direction": getattr(comparison, 'overall_direction', 'unknown').value 
                if hasattr(comparison, 'overall_direction') else 'unknown'
        }
        
        if hasattr(comparison, 'metric_deltas'):
            summary["significant_metrics"] = [
                {
                    "metric": d.metric_name,
                    "delta_percent": d.delta_percent,
                    "significance": d.significance
                }
                for d in comparison.metric_deltas 
                if d.significance in ['high', 'medium']
            ]
        
        return summary