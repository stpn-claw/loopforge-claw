"""
VESPERCLAW episode closure orchestrator.
Patch D: Minimal stitching layer connecting episode results → belief updates → founder-facing packets.

This is NOT a generic framework. This is ONE function that closes one episode loop.
"""

from typing import Dict, Any, Optional
import os

from .episode_slice import EpisodeSliceResult
from .belief_update import BeliefUpdateHook, BeliefUpdateSummary
from .episode_packet import create_episode_packet, EpisodePacket


def run_episode_closure(
    episode_result: EpisodeSliceResult,
    belief_hook: BeliefUpdateHook,
    memory_dir: str = "memory/episodes"
) -> Dict[str, Any]:
    """
    Run complete episode closure: apply belief updates and generate founder-facing packet.
    
    This is the smallest true missing seam: one function that connects
    EpisodeSliceResult → BeliefUpdateHook → EpisodePacket → persisted artifact.
    
    Args:
        episode_result: Output from EpisodeHarness.run_episode_slice()
        belief_hook: Pre-configured BeliefUpdateHook instance
        memory_dir: Workspace directory for saved episodes (default: "memory/episodes")
    
    Returns:
        Closure metadata dict with packet path, belief outcome, and counts
    """
    # Step 1: Apply belief updates through existing hook
    belief_summary = belief_hook.update_beliefs_from_episode(
        episode_result=episode_result
    )
    
    # Determine belief outcome string
    if belief_summary.updates_applied:
        belief_outcome = "updated"
    elif belief_summary.beliefs_created:
        belief_outcome = "created"
    else:
        belief_outcome = "no-update"
    
    # Step 2: Generate episode packet using existing creator
    what_next = ""
    if belief_summary.no_update_reason:
        what_next = f"No belief updates applied: {belief_summary.no_update_reason}"
    elif belief_summary.updates_applied or belief_summary.beliefs_created:
        what_next = "Continue observing this metric with additional episodes before drawing conclusions."
    else:
        what_next = "Gather more episode evidence before forming tentative beliefs."
    
    packet = create_episode_packet(
        episode_result=episode_result,
        belief_summary=belief_summary,
        what_next=what_next
    )
    
    # Step 3: Persist founder-readable artifact
    os.makedirs(memory_dir, exist_ok=True)
    filepath = packet.save_to_memory(memory_dir=memory_dir)
    
    # Step 4: Return structured closure metadata
    return {
        "episode_id": episode_result.episode_id,
        "scenario_name": episode_result.scenario_name,
        "packet_path": filepath,
        "belief_outcome": belief_outcome,
        "updates_applied": len(belief_summary.updates_applied),
        "beliefs_created": len(belief_summary.beliefs_created),
        "beliefs_updated": len(belief_summary.beliefs_updated) if hasattr(belief_summary, 'beliefs_updated') else 0,
        "no_update_reason": belief_summary.no_update_reason
    }
