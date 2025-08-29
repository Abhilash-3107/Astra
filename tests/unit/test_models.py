"""
Unit tests for data models
"""

import pytest
from datetime import datetime

from src.customer_support_agent.models.payload import CustomerPayload, TicketPriority
from src.customer_support_agent.models.state import AgentState, StageResult, StageStatus, ExecutionContext, StageMode


def test_customer_payload_creation():
    """Test customer payload creation and basic functionality"""
    
    payload = CustomerPayload(
        customer_name="Test User",
        email="test@example.com",
        query="Test query",
        priority=TicketPriority.MEDIUM,
        ticket_id="TEST-001"
    )
    
    assert payload.customer_name == "Test User"
    assert payload.email == "test@example.com"
    assert payload.priority == TicketPriority.MEDIUM
    assert payload.ticket_id == "TEST-001"
    assert isinstance(payload.created_at, datetime)
    assert len(payload.stage_history) == 0
    assert len(payload.processing_notes) == 0


def test_payload_stage_tracking():
    """Test stage tracking functionality"""
    
    payload = CustomerPayload(
        customer_name="Test User",
        email="test@example.com", 
        query="Test query",
        priority=TicketPriority.LOW,
        ticket_id="TEST-002"
    )
    
    # Test adding stage notes
    payload.add_stage_note("INTAKE", "Payload accepted")
    assert len(payload.processing_notes) == 1
    assert "[INTAKE]" in payload.processing_notes[0]
    
    # Test marking stages complete
    payload.mark_stage_complete("INTAKE")
    assert "INTAKE" in payload.stage_history
    assert len(payload.stage_history) == 1


def test_agent_state_creation():
    """Test agent state creation"""
    
    payload = CustomerPayload(
        customer_name="Test User",
        email="test@example.com",
        query="Test query", 
        priority=TicketPriority.HIGH,
        ticket_id="TEST-003"
    )
    
    context = ExecutionContext(
        session_id="test-session",
        current_stage="INTAKE",
        execution_mode=StageMode.DETERMINISTIC
    )
    
    state = AgentState(payload=payload, context=context)
    
    assert state.payload.customer_name == "Test User"
    assert state.context.session_id == "test-session"
    assert state.current_stage_index == 0
    assert not state.is_complete
    assert not state.requires_human_input
    assert not state.escalated


def test_stage_result():
    """Test stage result creation"""
    
    result = StageResult(
        stage_name="UNDERSTAND",
        status=StageStatus.COMPLETED,
        started_at=datetime.utcnow()
    )
    
    assert result.stage_name == "UNDERSTAND"
    assert result.status == StageStatus.COMPLETED
    assert isinstance(result.started_at, datetime)
