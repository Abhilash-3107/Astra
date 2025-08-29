"""
Integration tests for the customer support agent
"""

import pytest

from src.customer_support_agent.core.agent import CustomerSupportAgent
from src.customer_support_agent.utils.config_loader import load_agent_config
from src.customer_support_agent.utils.demo_data import create_sample_payload


@pytest.mark.asyncio
async def test_full_workflow_execution():
    """Test complete workflow execution with mock servers"""
    
    # Load configuration
    config = load_agent_config("config/agent_config.yaml")
    
    # Initialize agent with mock servers
    agent = CustomerSupportAgent(config, use_mock_servers=True)
    
    # Create test payload
    payload = create_sample_payload()
    
    # Run workflow
    final_state = await agent.run(payload)
    
    # Verify workflow completed successfully
    assert final_state.is_complete
    assert final_state.error_count == 0
    assert len(final_state.stage_results) == 11
    
    # Verify all stages executed successfully
    for result in final_state.stage_results:
        assert result.status.value == "completed"
        assert result.execution_time_ms is not None
    
    # Verify payload was enriched
    assert final_state.payload.parsed_request is not None
    assert final_state.payload.extracted_entities is not None
    assert final_state.payload.generated_response is not None


@pytest.mark.asyncio
async def test_agent_status_tracking():
    """Test agent status tracking functionality"""
    
    config = load_agent_config("config/agent_config.yaml")
    agent = CustomerSupportAgent(config, use_mock_servers=True)
    payload = create_sample_payload()
    
    # Run workflow
    final_state = await agent.run(payload)
    
    # Get status
    session_id = final_state.context.session_id
    status = agent.get_status(session_id)
    
    assert status is not None
    assert status["session_id"] == session_id
    assert status["is_complete"] is True
    assert status["total_stages"] == 11
    assert status["error_count"] == 0


@pytest.mark.asyncio
async def test_state_persistence():
    """Test state management and persistence"""
    
    config = load_agent_config("config/agent_config.yaml")
    agent = CustomerSupportAgent(config, use_mock_servers=True)
    payload = create_sample_payload()
    
    # Run workflow
    final_state = await agent.run(payload)
    
    # Verify state was persisted
    session_id = final_state.context.session_id
    retrieved_state = agent.state_manager.get_state(session_id)
    
    assert retrieved_state is not None
    assert retrieved_state.context.session_id == session_id
    assert retrieved_state.is_complete is True
