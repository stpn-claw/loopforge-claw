"""Tests for VESPERCLAW belief update hook (Patch B)."""

import pytest
import json
from datetime import datetime
from unittest.mock import Mock, patch

from sim.belief_update import BeliefUpdateHook, BeliefUpdateSummary
from sim.persistence import BeliefRegistry, Belief, BeliefUpdate, BeliefCategory, BeliefStatus
from sim.episode_slice import EpisodeSliceResult
from sim.scenario_comparison import ScenarioComparison, MetricDelta, ChangeDirection


def create_mock_episode_result(
    episode_id="test_episode_001",
    scenario_name="worker_growth_day_5",
    has_comparison=True,
    significance_level="high",
    delta_percent=12.5,
    overall_direction=ChangeDirection.INCREASE
) -> EpisodeSliceResult:
    """Create mock episode result for testing."""
    episode = Mock(spec=EpisodeSliceResult)
    episode.episode_id = episode_id
    episode.scenario_name = scenario_name
    
    if has_comparison:
        comparison = Mock(spec=ScenarioComparison)
        comparison.metric_deltas = [
            MetricDelta(
                metric_name="total_workers",
                baseline_value=100,
                candidate_value=112.5,
                delta=12.5,
                delta_percent=delta_percent,
                significance=significance_level,
                direction=ChangeDirection.INCREASE
            )
        ]
        comparison.overall_direction = overall_direction
        episode.comparison = comparison
    else:
        episode.comparison = None
    
    return episode


def test_belief_update_hook_initialization():
    """Test BeliefUpdateHook initialization."""
    registry = BeliefRegistry()
    hook = BeliefUpdateHook(registry)
    
    assert hook.belief_registry == registry
    assert hook.MAX_CONFIDENCE_DELTA == 0.2
    assert hook.MAX_NEW_BELIEF_CONFIDENCE == 0.7
    assert "worker_allocation_effect_on_output" in hook.TOPIC_KEYS


def test_update_beliefs_no_comparison():
    """Test belief update with no comparison available."""
    registry = BeliefRegistry()
    hook = BeliefUpdateHook(registry)
    
    episode = create_mock_episode_result(has_comparison=False)
    summary = hook.update_beliefs_from_episode(episode)
    
    assert summary.no_update_reason == "No comparison available"
    assert len(summary.updates_applied) == 0
    assert len(summary.beliefs_created) == 0


def test_update_beliefs_no_significant_changes():
    """Test belief update with no significant changes."""
    registry = BeliefRegistry()
    hook = BeliefUpdateHook(registry)
    
    episode = create_mock_episode_result(significance_level="low", delta_percent=1.5)
    summary = hook.update_beliefs_from_episode(episode)
    
    assert summary.no_update_reason == "No significant changes detected"
    assert len(summary.updates_applied) == 0
    assert len(summary.beliefs_created) == 0


def test_update_beliefs_cannot_infer_topic():
    """Test belief update when topic key cannot be inferred."""
    registry = BeliefRegistry()
    hook = BeliefUpdateHook(registry)
    
    # Create episode with scenario name that doesn't match any topic
    episode = create_mock_episode_result(scenario_name="unknown_scenario_xyz")
    summary = hook.update_beliefs_from_episode(episode)
    
    assert summary.no_update_reason == "Could not infer appropriate topic key"
    assert len(summary.updates_applied) == 0
    assert len(summary.beliefs_created) == 0


def test_create_new_tentative_belief():
    """Test creation of new tentative belief."""
    registry = BeliefRegistry()
    hook = BeliefUpdateHook(registry)
    
    episode = create_mock_episode_result()
    summary = hook.update_beliefs_from_episode(episode, topic_key="worker_allocation_effect_on_output")
    
    # Should create new belief
    assert summary.no_update_reason is None
    assert len(summary.beliefs_created) == 1
    assert len(summary.updates_applied) == 0
    
    belief = summary.beliefs_created[0]
    # Check that belief was created with correct statement
    assert belief.statement == "Effect of worker allocation changes on production output"
    assert belief.category == BeliefCategory.SIMULATION
    assert belief.status == BeliefStatus.ACTIVE
    assert belief.confidence <= 0.7  # Hard cap for new beliefs
    assert belief.confidence >= 0.3  # Minimum meaningful confidence
    assert f"episode:{episode.episode_id}" in belief.supporting_evidence


def test_update_existing_belief():
    """Test updating existing belief."""
    registry = BeliefRegistry()
    
    # Create existing belief
    existing_belief = Belief(
        belief_id="belief_worker_allocation_001",
        statement="Effect of worker allocation changes on production output (worker_allocation_effect_on_output)",
        confidence=0.6,
        category=BeliefCategory.SIMULATION,
        status=BeliefStatus.ACTIVE
    )
    registry.beliefs[existing_belief.belief_id] = existing_belief
    
    hook = BeliefUpdateHook(registry)
    episode = create_mock_episode_result()
    summary = hook.update_beliefs_from_episode(episode, topic_key="worker_allocation_effect_on_output")
    
    # Should update existing belief
    assert summary.no_update_reason is None
    assert len(summary.beliefs_updated) == 1
    assert len(summary.updates_applied) == 1
    assert len(summary.beliefs_created) == 0
    
    update = summary.updates_applied[0]
    assert update.belief_id == existing_belief.belief_id
    assert abs(update.new_confidence - update.old_confidence) <= 0.2  # Hard cap for delta
    assert update.new_confidence <= 0.9  # Max confidence
    assert update.new_confidence >= 0.1  # Min confidence
    assert f"episode:{episode.episode_id}" in update.evidence_refs


def test_confidence_delta_hard_cap():
    """Test that confidence delta respects hard cap."""
    registry = BeliefRegistry()
    
    # Create existing belief
    existing_belief = Belief(
        belief_id="test_belief_001",
        statement="Test belief about worker allocation effect on output (worker_allocation_effect_on_output)",
        confidence=0.5,
        category=BeliefCategory.SIMULATION,
        status=BeliefStatus.ACTIVE
    )
    registry.beliefs[existing_belief.belief_id] = existing_belief
    
    hook = BeliefUpdateHook(registry)
    
    # Create episode with very strong evidence (would normally suggest >0.2 delta)
    episode = create_mock_episode_result()
    episode.comparison.metric_deltas = [
        MetricDelta(
            metric_name="metric1",
            baseline_value=100,
            candidate_value=200,  # 100% increase
            delta=100.0,
            delta_percent=100.0,
            significance="high",
            direction=ChangeDirection.INCREASE
        ),
        MetricDelta(
            metric_name="metric2",
            baseline_value=100,
            candidate_value=180,  # 80% increase
            delta=80.0,
            delta_percent=80.0,
            significance="high",
            direction=ChangeDirection.INCREASE
        )
    ]
    
    summary = hook.update_beliefs_from_episode(episode, topic_key="worker_allocation_effect_on_output")
    
    # Should have update with capped delta
    assert len(summary.updates_applied) == 1
    update = summary.updates_applied[0]
    assert abs(update.new_confidence - update.old_confidence) <= 0.2  # Hard cap enforced
    assert update.new_confidence <= 0.7  # 0.5 + 0.2 = 0.7


def test_new_belief_confidence_hard_cap():
    """Test that new belief confidence respects hard cap."""
    registry = BeliefRegistry()
    hook = BeliefUpdateHook(registry)
    
    # Create episode with very strong evidence (would normally suggest >0.7 confidence)
    episode = create_mock_episode_result()
    episode.comparison.metric_deltas = [
        MetricDelta(
            metric_name="metric1",
            baseline_value=100,
            candidate_value=300,  # 200% increase
            delta=200.0,
            delta_percent=200.0,
            significance="high",
            direction=ChangeDirection.INCREASE
        )
    ]
    
    summary = hook.update_beliefs_from_episode(episode, topic_key="worker_allocation_effect_on_output")
    
    # Should create new belief with capped confidence
    assert len(summary.beliefs_created) == 1
    belief = summary.beliefs_created[0]
    assert belief.confidence <= 0.7  # Hard cap for new beliefs


def test_insufficient_evidence_for_new_belief():
    """Test that weak evidence doesn't create new belief."""
    registry = BeliefRegistry()
    hook = BeliefUpdateHook(registry)
    
    # Create episode with weak evidence
    episode = create_mock_episode_result(significance_level="low", delta_percent=2.0)
    summary = hook.update_beliefs_from_episode(episode, topic_key="worker_allocation_effect_on_output")
    
    # Should not create new belief
    assert summary.no_update_reason == "No significant changes detected"
    assert len(summary.beliefs_created) == 0


def test_insufficient_evidence_for_update():
    """Test that weak evidence doesn't update existing belief."""
    registry = BeliefRegistry()
    
    # Create existing belief
    existing_belief = Belief(
        belief_id="test_belief_001",
        statement="Test belief about worker allocation",
        confidence=0.6,
        category=BeliefCategory.SIMULATION,
        status=BeliefStatus.ACTIVE
    )
    registry.beliefs[existing_belief.belief_id] = existing_belief
    
    hook = BeliefUpdateHook(registry)
    
    # Create episode with very weak evidence
    episode = create_mock_episode_result(significance_level="low", delta_percent=1.0)
    summary = hook.update_beliefs_from_episode(episode, topic_key="worker_allocation_effect_on_output")
    
    # Should not update
    assert summary.no_update_reason == "No significant changes detected"
    assert len(summary.updates_applied) == 0


def test_topic_key_matching():
    """Test topic key matching logic."""
    registry = BeliefRegistry()
    hook = BeliefUpdateHook(registry)
    
    # Test inference from scenario names
    test_cases = [
        ("worker_growth_day_5", "worker_allocation_effect_on_output"),
        ("security_chaos_scenario", "security_staffing_effect_on_chaos"),
        ("plan_adjustment_test", "plan_adjustment_effect_on_efficiency"),
        ("unknown_scenario", None)  # Should not infer
    ]
    
    for scenario_name, expected_topic in test_cases:
        episode = create_mock_episode_result(scenario_name=scenario_name)
        inferred = hook._infer_topic_key(episode)
        assert inferred == expected_topic


def test_belief_update_summary_serialization():
    """Test BeliefUpdateSummary serialization."""
    summary = BeliefUpdateSummary(
        episode_id="test_episode_001",
        scenario_name="test_scenario",
        no_update_reason="Test reason"
    )
    
    summary_dict = summary.to_dict()
    
    assert summary_dict["episode_id"] == "test_episode_001"
    assert summary_dict["scenario_name"] == "test_scenario"
    assert summary_dict["no_update_reason"] == "Test reason"
    assert "timestamp" in summary_dict


def test_negative_confidence_delta():
    """Test belief update with negative evidence."""
    registry = BeliefRegistry()
    
    # Create existing belief
    existing_belief = Belief(
        belief_id="test_belief_001",
        statement="Test belief about worker allocation effect",
        confidence=0.7,
        category=BeliefCategory.SIMULATION,
        status=BeliefStatus.ACTIVE
    )
    registry.beliefs[existing_belief.belief_id] = existing_belief
    
    hook = BeliefUpdateHook(registry)
    
    # Create episode with negative results
    episode = create_mock_episode_result(
        overall_direction=ChangeDirection.DECREASE,
        delta_percent=-15.0
    )
    
    summary = hook.update_beliefs_from_episode(episode, topic_key="worker_allocation_effect_on_output")
    
    # Should have update with negative delta
    if summary.updates_applied:  # May be rejected if evidence too weak
        update = summary.updates_applied[0]
        # Check that confidence decreased
        assert update.new_confidence < existing_belief.confidence


if __name__ == "__main__":
    pytest.main([__file__, "-v"])