"""
State management for the Lang Graph Agent
"""

import json
from typing import Dict, Any, Optional
from datetime import datetime

from ..models.state import AgentState, ExecutionContext, StageMode
from ..models.payload import CustomerPayload


class StateManager:
    """Manages agent state persistence and retrieval"""
    
    def __init__(self):
        # In-memory storage for now (can be extended to Redis/DB later)
        self._states: Dict[str, AgentState] = {}
        self._state_history: Dict[str, list] = {}
    
    def create_state(self, payload: CustomerPayload, session_id: str) -> AgentState:
        """Create a new agent state"""        
        context = ExecutionContext(
            session_id=session_id,
            current_stage="INTAKE",
            execution_mode=StageMode.DETERMINISTIC
        )
        
        state = AgentState(
            payload=payload,
            context=context
        )
        
        self._states[session_id] = state
        self._state_history[session_id] = []
        
        return state
    
    def get_state(self, session_id: str) -> Optional[AgentState]:
        """Retrieve agent state by session ID"""
        return self._states.get(session_id)
    
    def update_state(self, session_id: str, state: AgentState) -> None:
        """Update agent state"""
        if session_id in self._states:
            # Save snapshot to history
            self._save_state_snapshot(session_id, state)
            
            # Update current state
            self._states[session_id] = state
    
    def delete_state(self, session_id: str) -> bool:
        """Delete agent state"""
        if session_id in self._states:
            del self._states[session_id]
            if session_id in self._state_history:
                del self._state_history[session_id]
            return True
        return False
    
    def _save_state_snapshot(self, session_id: str, state: AgentState) -> None:
        """Save a snapshot of the state to history"""
        if session_id not in self._state_history:
            self._state_history[session_id] = []
        
        snapshot = {
            "timestamp": datetime.utcnow().isoformat(),
            "current_stage": state.context.current_stage,
            "stage_index": state.current_stage_index,
            "payload_hash": hash(str(state.payload.dict())),
            "is_complete": state.is_complete
        }
        
        self._state_history[session_id].append(snapshot)
    
    def get_state_history(self, session_id: str) -> list:
        """Get state change history"""
        return self._state_history.get(session_id, [])
    
    def get_all_sessions(self) -> list:
        """Get all active session IDs"""
        return list(self._states.keys())
    
    def export_state(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Export state as JSON-serializable dictionary"""
        state = self.get_state(session_id)
        if state:
            return state.dict()
        return None
    
    def import_state(self, session_id: str, state_data: Dict[str, Any]) -> AgentState:
        """Import state from dictionary"""
        state = AgentState(**state_data)
        self._states[session_id] = state
        return state
    
    def cleanup_old_sessions(self, max_age_hours: int = 24) -> int:
        """Clean up old sessions"""
        current_time = datetime.utcnow()
        sessions_to_remove = []
        
        for session_id, state in self._states.items():
            age_hours = (current_time - state.workflow_started_at).total_seconds() / 3600
            if age_hours > max_age_hours:
                sessions_to_remove.append(session_id)
        
        for session_id in sessions_to_remove:
            self.delete_state(session_id)
        
        return len(sessions_to_remove)
