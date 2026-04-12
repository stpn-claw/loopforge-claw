"""Tests for VESPERCLAW episode packet generator (Patch C)."""

import pytest
import os
import tempfile
from datetime import datetime

from sim.episode_packet import EpisodePacket, create_episode_packet, generate_episode_packet
from sim.episode_slice import EpisodeSliceResult
from sim.belief_update import BeliefUpdateSummary
from sim.persistence import Belief, BeliefUpdate, BeliefCategory, BeliefStatus


def create_mock_episode_result() -> EpisodeSliceResult:
    """Create mock episode result for testing."""
    return EpisodeSliceResult(
        episode_id="test_episode_001",
        scenario_name="worker_growth_day_5",
        timestamp="2026-04-12T09:46:00-04:00"
    )


def create_mock_belief_summary_updated() -> BeliefUpdateSummary:
    """Create mock belief summary with update."""
    summary = BeliefUpdateSummary(
        episode_id="test_episode_001",
        scenario_name="worker_growth_day_5"
    )
    
    # Add mock update
    update = BeliefUpdate(
        update_id="update_test_001",
        timestamp="2026-04-12T09:46:00-04:00",
        belief_id="belief_worker_allocation_001",
        old_confidence=0.6,
        new_confidence=0.75,
        reason="Episode test_episode_001 provided evidence: production_output: +5.0% (medium)",
        evidence_refs=["episode:test_episode_001"]
    )
    
    belief = Belief(
        belief_id="belief_worker_allocation_001",
        statement="Effect of worker allocation changes on production output",
        confidence=0.75,
        category=BeliefCategory.SIMULATION,
        status=BeliefStatus.ACTIVE
    )
    
    summary.updates_applied.append(update)
    summary.beliefs_updated.append(belief)
    
    return summary


def create_mock_belief_summary_created() -> BeliefUpdateSummary:
    """Create mock belief summary with new belief creation."""
    summary = BeliefUpdateSummary(
        episode_id="test_episode_001",
        scenario_name="worker_growth_day_5"
    )
    
    belief = Belief(
        belief_id="belief_new_001",
        statement="Effect of security staffing on chaos levels",
        confidence=0.65,
        category=BeliefCategory.SIMULATION,
        status=BeliefStatus.ACTIVE
    )
    
    summary.beliefs_created.append(belief)
    
    return summary


def create_mock_belief_summary_no_update() -> BeliefUpdateSummary:
    """Create mock belief summary with no update."""
    return BeliefUpdateSummary(
        episode_id="test_episode_001",
        scenario_name="worker_growth_day_5",
        no_update_reason="No significant changes detected"
    )


def test_episode_packet_creation():
    """Test basic episode packet creation."""
    packet = EpisodePacket(
        episode_id="test_episode_001",
        timestamp="2026-04-12T09:46:00-04:00",
        scenario_name="worker_growth_day_5",
        belief_outcome="updated",
        what_next="Consider testing different allocation patterns."
    )
    
    assert packet.episode_id == "test_episode_001"
    assert packet.scenario_name == "worker_growth_day_5"
    assert packet.belief_outcome == "updated"
    assert packet.what_next == "Consider testing different allocation patterns."


def test_episode_packet_markdown_updated():
    """Test markdown generation for updated belief outcome."""
    packet = EpisodePacket(
        episode_id="test_episode_001",
        timestamp="2026-04-12T09:46:00-04:00",
        scenario_name="worker_growth_day_5",
        intervention_type="plan_adjustment",
        intervention_params={"room_1": "+2", "room_2": "-2"},
        validation_result="Accepted",
        risk_class="R1",
        baseline_summary={"workers": 18, "output": 500},
        intervention_summary={"workers": 18, "output": 525},
        overall_direction="Increase",
        significant_changes=[
            {"metric": "production_output", "delta_percent": 5.0, "significance": "medium"},
            {"metric": "worker_satisfaction", "delta_percent": -6.7, "significance": "medium"}
        ],
        belief_outcome="updated",
        belief_details={
            "statement": "Effect of worker allocation changes on production output",
            "old_confidence": 0.6,
            "new_confidence": 0.75,
            "delta": 0.15,
            "evidence": "Episode test_episode_001 provided evidence: production_output: +5.0% (medium)"
        },
        what_next="Consider testing different allocation patterns to understand worker satisfaction tradeoffs."
    )
    
    markdown = packet.to_markdown()
    
    # Check key sections
    assert "# Episode: test_episode_001" in markdown
    assert "**Scenario**: worker_growth_day_5" in markdown
    assert "## Intervention" in markdown
    assert "**Type**: plan_adjustment" in markdown
    assert "## Execution Results" in markdown
    assert "## Comparison" in markdown
    assert "**Overall Direction**: Increase" in markdown
    assert "## Belief Updates" in markdown
    assert "**Outcome**: updated" in markdown
    assert "**Updated Belief**: Effect of worker allocation changes on production output" in markdown
    assert "Old confidence: 0.60" in markdown
    assert "New confidence: 0.75" in markdown
    assert "Delta: +0.15" in markdown
    assert "## What Next" in markdown


def test_episode_packet_markdown_created():
    """Test markdown generation for created belief outcome."""
    packet = EpisodePacket(
        episode_id="test_episode_001",
        timestamp="2026-04-12T09:46:00-04:00",
        scenario_name="worker_growth_day_5",
        belief_outcome="created",
        belief_details={
            "statement": "Effect of security staffing on chaos levels",
            "confidence": 0.65,
            "evidence": "Episode test_episode_001 evidence"
        },
        what_next="Test security staffing changes in different scenarios."
    )
    
    markdown = packet.to_markdown()
    
    assert "**Outcome**: created" in markdown
    assert "**New Belief**: Effect of security staffing on chaos levels" in markdown
    assert "Initial confidence: 0.65" in markdown


def test_episode_packet_markdown_no_update():
    """Test markdown generation for no-update outcome."""
    packet = EpisodePacket(
        episode_id="test_episode_001",
        timestamp="2026-04-12T09:46:00-04:00",
        scenario_name="worker_growth_day_5",
        belief_outcome="no-update",
        no_update_reason="No significant changes detected",
        what_next="Try different intervention parameters or scenario."
    )
    
    markdown = packet.to_markdown()
    
    assert "**Outcome**: no-update" in markdown
    assert "**No belief updates from this episode**" in markdown
    assert "**Reason**: No significant changes detected" in markdown
    assert "- Evidence too weak or ambiguous" in markdown


def test_save_to_memory():
    """Test saving packet to memory directory."""
    packet = EpisodePacket(
        episode_id="test_save_001",
        timestamp="2026-04-12T09:46:00-04:00",
        scenario_name="test_scenario",
        belief_outcome="no-update"
    )
    
    with tempfile.TemporaryDirectory() as tmpdir:
        memory_dir = os.path.join(tmpdir, "memory", "episodes")
        filepath = packet.save_to_memory(memory_dir)
        
        assert os.path.exists(filepath)
        assert filepath.endswith("test_save_001.md")
        
        with open(filepath, "r", encoding="utf-8") as f:
            content = f.read()
            assert "# Episode: test_save_001" in content


def test_save_example():
    """Test saving example packet to traces directory."""
    packet = EpisodePacket(
        episode_id="test_example_001",
        timestamp="2026-04-12T09:46:00-04:00",
        scenario_name="test_scenario",
        belief_outcome="no-update"
    )
    
    with tempfile.TemporaryDirectory() as tmpdir:
        traces_dir = os.path.join(tmpdir, "traces")
        filepath = packet.save_example(traces_dir)
        
        assert os.path.exists(filepath)
        assert filepath.endswith("test_example_001_episode-packet_example.md")
        
        with open(filepath, "r", encoding="utf-8") as f:
            content = f.read()
            assert "# Episode: test_example_001" in content


def test_create_episode_packet_updated():
    """Test creating packet from episode result with belief update."""
    episode_result = create_mock_episode_result()
    episode_result.candidate_intervention = {
        "intervention_type": "plan_adjustment",
        "parameters": {"room_1": 12, "room_2": 6}
    }
    
    # Mock validation result
    class MockValidationResult:
        supported = True
        risk_class = type('RiskClass', (), {'value': 'R1'})()
    
    episode_result.validation_result = MockValidationResult()
    
    # Mock scenario runs with summaries
    class MockScenarioRun:
        summary = {"workers": 18, "output": 500}
    
    episode_result.baseline_run = MockScenarioRun()
    episode_result.intervention_run = MockScenarioRun()
    episode_result.intervention_run.summary = {"workers": 18, "output": 525}
    
    # Mock comparison
    class MockMetricDelta:
        def __init__(self):
            self.metric_name = "production_output"
            self.delta_percent = 5.0
            self.significance = "medium"
    
    class MockComparison:
        metric_deltas = [MockMetricDelta()]
        overall_direction = type('Direction', (), {'value': 'Increase'})()
    
    episode_result.comparison = MockComparison()
    
    belief_summary = create_mock_belief_summary_updated()
    packet = create_episode_packet(episode_result, belief_summary, "Test next step")
    
    assert packet.episode_id == "test_episode_001"
    assert packet.scenario_name == "worker_growth_day_5"
    assert packet.intervention_type == "plan_adjustment"
    assert packet.belief_outcome == "updated"
    assert packet.what_next == "Test next step"


def test_create_episode_packet_created():
    """Test creating packet from episode result with new belief."""
    episode_result = create_mock_episode_result()
    belief_summary = create_mock_belief_summary_created()
    packet = create_episode_packet(episode_result, belief_summary)
    
    assert packet.belief_outcome == "created"
    assert packet.belief_details is not None
    assert packet.belief_details["statement"] == "Effect of security staffing on chaos levels"


def test_create_episode_packet_no_update():
    """Test creating packet from episode result with no belief update."""
    episode_result = create_mock_episode_result()
    belief_summary = create_mock_belief_summary_no_update()
    packet = create_episode_packet(episode_result, belief_summary)
    
    assert packet.belief_outcome == "no-update"
    assert packet.no_update_reason == "No significant changes detected"


def test_generate_episode_packet():
    """Test generate_episode_packet function with saving."""
    episode_result = create_mock_episode_result()
    belief_summary = create_mock_belief_summary_updated()
    
    with tempfile.TemporaryDirectory() as tmpdir:
        memory_dir = os.path.join(tmpdir, "memory", "episodes")
        traces_dir = os.path.join(tmpdir, "traces")
        
        # Monkey patch save methods to use temp directories
        original_save_to_memory = EpisodePacket.save_to_memory
        original_save_example = EpisodePacket.save_example
        
        def mock_save_to_memory(self, mem_dir="memory/episodes"):
            return original_save_to_memory(self, memory_dir)
        
        def mock_save_example(self, trace_dir="traces"):
            return original_save_example(self, traces_dir)
        
        EpisodePacket.save_to_memory = mock_save_to_memory
        EpisodePacket.save_example = mock_save_example
        
        try:
            packet = generate_episode_packet(
                episode_result,
                belief_summary,
                "Test next step",
                save_to_memory=True,
                save_example=True
            )
            
            # Check memory file was created
            memory_file = os.path.join(memory_dir, "test_episode_001.md")
            assert os.path.exists(memory_file)
            
            # Check example file was created
            example_file = os.path.join(traces_dir, "test_episode_001_episode-packet_example.md")
            assert os.path.exists(example_file)
            
            assert packet.episode_id == "test_episode_001"
            
        finally:
            # Restore original methods
            EpisodePacket.save_to_memory = original_save_to_memory
            EpisodePacket.save_example = original_save_example


def test_episode_packet_what_next_constraint():
    """Test that what_next field remains brief and evidence-tethered."""
    packet = EpisodePacket(
        episode_id="test_001",
        timestamp="2026-04-12T09:46:00-04:00",
        scenario_name="test_scenario",
        belief_outcome="no-update",
        what_next="Brief evidence-tethered suggestion."
    )
    
    markdown = packet.to_markdown()
    assert "Brief evidence-tethered suggestion." in markdown
    
    # Test that very long what_next is still included (formatting responsibility)
    long_what_next = "A" * 500
    packet.what_next = long_what_next
    markdown = packet.to_markdown()
    assert long_what_next in markdown


if __name__ == "__main__":
    pytest.main([__file__, "-v"])