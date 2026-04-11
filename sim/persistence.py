"""
VESPERCLAW-compatible state and belief persistence layer.

This module provides persistent self-model storage for VESPERCLAW
so cycle traces can connect to enduring runtime state.
"""

from __future__ import annotations

from dataclasses import dataclass, asdict, field
from typing import Dict, List, Any, Optional, Union
import json
from datetime import datetime
from enum import Enum
import os
from pathlib import Path


class BeliefCategory(Enum):
    """Categories for beliefs."""
    SIMULATION = "simulation"
    INTERVENTION = "intervention"
    BALANCE = "balance"
    UI_UX = "ui_ux"
    PERFORMANCE = "performance"
    FOUNDER = "founder"
    SYSTEM = "system"
    UNKNOWN = "unknown"


class BeliefStatus(Enum):
    """Status of a belief."""
    ACTIVE = "active"
    CHALLENGED = "challenged"
    ARCHIVED = "archived"
    SUPERSEDED = "superseded"


@dataclass
class ClawState:
    """Persistent VESPERCLAW runtime state."""
    schema_version: str = "1.0.0"
    timestamp: str = ""  # ISO 8601
    
    # Primary state vector
    active_season_name: str = ""
    current_prime_goal: str = ""
    current_season_goal: str = ""
    current_short_arc_goal: str = ""
    current_cycle_goal: str = ""
    
    # Impulse salience (what's top of mind)
    impulse_salience: List[str] = field(default_factory=list)
    
    # Recent triumphs/regrets
    recent_triumphs: List[str] = field(default_factory=list)
    recent_regrets: List[str] = field(default_factory=list)
    
    # Operational state
    workspace_health: str = "unknown"
    last_cycle_id: Optional[str] = None
    pending_approvals: List[str] = field(default_factory=list)
    open_regressions: List[str] = field(default_factory=list)
    
    def __post_init__(self):
        if not self.timestamp:
            self.timestamp = datetime.now().isoformat()


@dataclass
class Belief:
    """A single belief in the registry."""
    belief_id: str
    statement: str
    category: BeliefCategory = BeliefCategory.UNKNOWN
    confidence: float = 0.5  # 0.0 to 1.0
    origin: str = ""
    supporting_evidence: List[str] = field(default_factory=list)
    counterevidence: List[str] = field(default_factory=list)
    status: BeliefStatus = BeliefStatus.ACTIVE
    behavioral_implications: List[str] = field(default_factory=list)
    last_reaffirmed_at: Optional[str] = None
    last_challenged_at: Optional[str] = None
    created_at: str = ""  # ISO 8601
    updated_at: str = ""  # ISO 8601
    
    def __post_init__(self):
        if not self.created_at:
            self.created_at = datetime.now().isoformat()
        if not self.updated_at:
            self.updated_at = self.created_at


@dataclass
class BeliefUpdate:
    """Record of a belief confidence update."""
    update_id: str
    timestamp: str  # ISO 8601
    belief_id: str
    old_confidence: float
    new_confidence: float
    reason: str = ""
    linked_cycle_id: Optional[str] = None
    evidence_refs: List[str] = field(default_factory=list)


@dataclass
class BeliefRegistry:
    """Collection of beliefs with update history."""
    schema_version: str = "1.0.0"
    timestamp: str = ""  # ISO 8601
    beliefs: Dict[str, Belief] = field(default_factory=dict)
    update_history: List[BeliefUpdate] = field(default_factory=list)
    
    def __post_init__(self):
        if not self.timestamp:
            self.timestamp = datetime.now().isoformat()


class PersistenceManager:
    """Manages loading and saving of VESPERCLAW persistent state."""
    
    def __init__(self, workspace_root: Optional[str] = None):
        """
        Initialize persistence manager.
        
        Args:
            workspace_root: Root directory for workspace memory storage.
                           If None, uses current directory.
        """
        self.workspace_root = workspace_root or os.getcwd()
        self.memory_dir = os.path.join(self.workspace_root, "memory")
        
        # Ensure memory directory exists
        os.makedirs(self.memory_dir, exist_ok=True)
    
    # --- Claw State Management ---
    
    def load_claw_state(self, filename: str = "claw_state.json") -> ClawState:
        """
        Load Claw state from file.
        
        Args:
            filename: Filename within memory directory
        
        Returns:
            ClawState object
        """
        path = os.path.join(self.memory_dir, filename)
        
        if not os.path.exists(path):
            # Return default state if file doesn't exist
            return ClawState()
        
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # Convert to ClawState object
        return ClawState(**data)
    
    def save_claw_state(self, state: ClawState, filename: str = "claw_state.json") -> str:
        """
        Save Claw state to file.
        
        Args:
            state: ClawState object
            filename: Filename within memory directory
        
        Returns:
            Path to saved file
        """
        # Update timestamp
        state.timestamp = datetime.now().isoformat()
        
        # Convert to dict
        data = asdict(state)
        
        path = os.path.join(self.memory_dir, filename)
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2)
        
        return path
    
    # --- Belief Registry Management ---
    
    def load_belief_registry(self, filename: str = "belief_registry.json") -> BeliefRegistry:
        """
        Load belief registry from file.
        
        Args:
            filename: Filename within memory directory
        
        Returns:
            BeliefRegistry object
        """
        path = os.path.join(self.memory_dir, filename)
        
        if not os.path.exists(path):
            # Return empty registry if file doesn't exist
            return BeliefRegistry()
        
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # Reconstruct beliefs dictionary
        beliefs = {}
        for belief_id, belief_data in data.get("beliefs", {}).items():
            # Convert string enums back to enum values
            belief_data["category"] = BeliefCategory(belief_data["category"])
            belief_data["status"] = BeliefStatus(belief_data["status"])
            beliefs[belief_id] = Belief(**belief_data)
        
        # Reconstruct update history
        update_history = []
        for update_data in data.get("update_history", []):
            update_history.append(BeliefUpdate(**update_data))
        
        return BeliefRegistry(
            schema_version=data.get("schema_version", "1.0.0"),
            timestamp=data.get("timestamp", ""),
            beliefs=beliefs,
            update_history=update_history,
        )
    
    def save_belief_registry(self, registry: BeliefRegistry, filename: str = "belief_registry.json") -> str:
        """
        Save belief registry to file.
        
        Args:
            registry: BeliefRegistry object
            filename: Filename within memory directory
        
        Returns:
            Path to saved file
        """
        # Update timestamp
        registry.timestamp = datetime.now().isoformat()
        
        # Convert to dict
        data = asdict(registry)
        
        # Convert enums to strings for JSON serialization
        for belief_id, belief in data["beliefs"].items():
            belief["category"] = belief["category"].value
            belief["status"] = belief["status"].value
        
        path = os.path.join(self.memory_dir, filename)
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2)
        
        return path
    
    # --- Belief Update Management ---
    
    def record_belief_update(
        self,
        registry: BeliefRegistry,
        belief_id: str,
        new_confidence: float,
        reason: str = "",
        linked_cycle_id: Optional[str] = None,
        evidence_refs: Optional[List[str]] = None,
    ) -> BeliefUpdate:
        """
        Record a belief confidence update.
        
        Args:
            registry: BeliefRegistry to update
            belief_id: ID of belief to update
            new_confidence: New confidence value (0.0-1.0)
            reason: Reason for the update
            linked_cycle_id: Optional linked cycle ID
            evidence_refs: Optional list of evidence references
        
        Returns:
            BeliefUpdate object
        """
        if belief_id not in registry.beliefs:
            raise ValueError(f"Belief not found: {belief_id}")
        
        belief = registry.beliefs[belief_id]
        old_confidence = belief.confidence
        
        # Create update record
        update = BeliefUpdate(
            update_id=f"update_{belief_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            timestamp=datetime.now().isoformat(),
            belief_id=belief_id,
            old_confidence=old_confidence,
            new_confidence=new_confidence,
            reason=reason,
            linked_cycle_id=linked_cycle_id,
            evidence_refs=evidence_refs or [],
        )
        
        # Update belief
        belief.confidence = new_confidence
        belief.updated_at = datetime.now().isoformat()
        
        if new_confidence > old_confidence:
            belief.last_reaffirmed_at = datetime.now().isoformat()
        elif new_confidence < old_confidence:
            belief.last_challenged_at = datetime.now().isoformat()
        
        # Add to history
        registry.update_history.append(update)
        
        return update
    
    def add_belief(
        self,
        registry: BeliefRegistry,
        statement: str,
        category: BeliefCategory = BeliefCategory.UNKNOWN,
        confidence: float = 0.5,
        origin: str = "",
        supporting_evidence: Optional[List[str]] = None,
        behavioral_implications: Optional[List[str]] = None,
    ) -> Belief:
        """
        Add a new belief to the registry.
        
        Args:
            registry: BeliefRegistry to update
            statement: Belief statement
            category: Belief category
            confidence: Initial confidence (0.0-1.0)
            origin: Origin of the belief
            supporting_evidence: Optional supporting evidence
            behavioral_implications: Optional behavioral implications
        
        Returns:
            Newly created Belief object
        """
        belief_id = f"belief_{category.value}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        belief = Belief(
            belief_id=belief_id,
            statement=statement,
            category=category,
            confidence=confidence,
            origin=origin,
            supporting_evidence=supporting_evidence or [],
            behavioral_implications=behavioral_implications or [],
        )
        
        registry.beliefs[belief_id] = belief
        
        return belief
    
    # --- Helper Methods ---
    
    def get_beliefs_by_category(self, registry: BeliefRegistry, category: BeliefCategory) -> List[Belief]:
        """Get all beliefs in a specific category."""
        return [b for b in registry.beliefs.values() if b.category == category]
    
    def get_active_beliefs(self, registry: BeliefRegistry) -> List[Belief]:
        """Get all active beliefs."""
        return [b for b in registry.beliefs.values() if b.status == BeliefStatus.ACTIVE]
    
    def get_high_confidence_beliefs(self, registry: BeliefRegistry, threshold: float = 0.7) -> List[Belief]:
        """Get beliefs with confidence above threshold."""
        return [b for b in registry.beliefs.values() if b.confidence >= threshold]
    
    def get_recent_updates(self, registry: BeliefRegistry, limit: int = 10) -> List[BeliefUpdate]:
        """Get most recent belief updates."""
        return sorted(
            registry.update_history,
            key=lambda u: u.timestamp,
            reverse=True
        )[:limit]


# --- Factory functions for example creation ---

def create_example_claw_state() -> ClawState:
    """Create an example Claw state for testing and documentation."""
    return ClawState(
        active_season_name="Bootstrap Season",
        current_prime_goal="Establish VESPERCLAW capability integration",
        current_season_goal="Build observation/evaluation/trace surfaces",
        current_short_arc_goal="Complete persistence layer",
        current_cycle_goal="Create example persistence artifacts",
        impulse_salience=[
            "Persistence layer implementation",
            "Belief registry structure",
            "Workspace vs repo storage boundaries",
        ],
        recent_triumphs=[
            "Cycle trace bundle generator completed",
            "All tests passing for previous patches",
            "Clean branch lineage maintained",
        ],
        recent_regrets=[
            "No active season goal defined yet",
            "Frontend runtime status unknown",
            "Intervention execution still missing",
        ],
        workspace_health="healthy",
        last_cycle_id="cycle_observe_20260411_075443",
        pending_approvals=[],
        open_regressions=[],
    )


def create_example_belief_registry() -> BeliefRegistry:
    """Create an example belief registry for testing and documentation."""
    registry = BeliefRegistry()
    manager = PersistenceManager()
    
    # Add example beliefs and store their IDs
    belief1 = manager.add_belief(
        registry,
        statement="Simulation is programmatically accessible via Python API",
        category=BeliefCategory.SIMULATION,
        confidence=0.9,
        origin="Capability gate verification",
        supporting_evidence=["Snapshot API works", "Scenario runner executes", "Tests pass"],
        behavioral_implications=["Can observe state", "Can run scenarios", "Can compare runs"],
    )
    
    belief2 = manager.add_belief(
        registry,
        statement="VESPERCLAW infrastructure can be integrated with Loopforge",
        category=BeliefCategory.SYSTEM,
        confidence=0.8,
        origin="R0/R1 patch progression",
        supporting_evidence=["Traces directory created", "Snapshot API added", "Scenario runner added"],
        behavioral_implications=["Continue integration work", "Maintain clean branch discipline"],
    )
    
    belief3 = manager.add_belief(
        registry,
        statement="Founder oversight is active and precise",
        category=BeliefCategory.FOUNDER,
        confidence=0.85,
        origin="Patch approval patterns",
        supporting_evidence=["Clear constraints provided", "Approval gates respected", "Feedback timely"],
        behavioral_implications=["Follow governance strictly", "Escalate when uncertain"],
    )
    
    belief4 = manager.add_belief(
        registry,
        statement="Test hygiene matters for integration quality",
        category=BeliefCategory.SYSTEM,
        confidence=0.75,
        origin="Test file reorganization experience",
        supporting_evidence=["Had to move test files to tests/", "Tests now organized properly"],
        behavioral_implications=["Keep tests in correct location", "Run tests before committing"],
    )
    
    # Record some example updates using the actual belief IDs
    manager.record_belief_update(
        registry,
        belief_id=belief1.belief_id,
        new_confidence=0.95,
        reason="Additional scenario comparison tests passed",
        linked_cycle_id="cycle_review_cmp_20260411_082200",
        evidence_refs=["test_scenario_comparison.py results"],
    )
    
    return registry


def create_example_belief_update_log() -> List[BeliefUpdate]:
    """Create an example belief update log for testing and documentation."""
    registry = create_example_belief_registry()
    manager = PersistenceManager()
    
    # Record a few more updates - get belief IDs from registry
    belief_ids = list(registry.beliefs.keys())
    if len(belief_ids) < 2:
        return []
    
    updates = []
    
    # Update first belief (simulation category)
    simulation_beliefs = [b for b in registry.beliefs.values() if b.category == BeliefCategory.SIMULATION]
    if simulation_beliefs:
        update1 = manager.record_belief_update(
            registry,
            belief_id=simulation_beliefs[0].belief_id,
            new_confidence=0.85,
            reason="Cycle trace bundle generator completed successfully",
            linked_cycle_id="cycle_observe_20260411_075443",
            evidence_refs=["test_cycle_trace.py results", "example_cycle_trace.json"],
        )
        updates.append(update1)
    
    # Update second belief (founder category)
    founder_beliefs = [b for b in registry.beliefs.values() if b.category == BeliefCategory.FOUNDER]
    if founder_beliefs:
        update2 = manager.record_belief_update(
            registry,
            belief_id=founder_beliefs[0].belief_id,
            new_confidence=0.9,
            reason="Persistence layer patch approved promptly",
            linked_cycle_id=None,  # No specific cycle yet
            evidence_refs=["Founder directive received"],
        )
        updates.append(update2)
    
    return updates