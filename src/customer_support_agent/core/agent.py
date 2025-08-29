"""
Main Lang Graph Agent implementation
"""

import asyncio
import time
from typing import Dict, Any, List, Optional
from datetime import datetime
import uuid

from langgraph.graph import StateGraph, END

from ..models.state import AgentState, StageResult, StageStatus, StageMode
from ..models.payload import CustomerPayload
from ..models.config import AgentConfig
from ..mcp.ability_router import AbilityRouter
from .state_manager import StateManager
from .stages import StageBase, stage_registry
# Import stages to trigger registration
from .. import stages


class CustomerSupportAgent:
    """Main Lang Graph Agent for Customer Support workflows"""
    
    def __init__(self, config: AgentConfig, use_mock_servers: bool = True):
        self.config = config
        self.ability_router = AbilityRouter(use_mock_servers=use_mock_servers)
        self.state_manager = StateManager()
        self.graph: Optional[StateGraph] = None
        
        # Initialize observability
        self._metrics_collector = None
        self._logger = None
        self._monitoring_service = None
        
        self._initialize_graph()
    
    @property
    def metrics_collector(self):
        """Lazy load metrics collector"""
        if self._metrics_collector is None:
            try:
                from ..observability.metrics import get_metrics_collector
                self._metrics_collector = get_metrics_collector()
            except ImportError:
                self._metrics_collector = None
        return self._metrics_collector
    
    @property
    def logger(self):
        """Lazy load logger"""
        if self._logger is None:
            try:
                from ..observability.logger import get_logger
                self._logger = get_logger("customer_support_agent")
            except ImportError:
                self._logger = None
        return self._logger
    
    @property
    def monitoring_service(self):
        """Lazy load monitoring service"""
        if self._monitoring_service is None:
            try:
                from ..observability.monitoring import get_monitoring_service
                self._monitoring_service = get_monitoring_service()
            except ImportError:
                self._monitoring_service = None
        return self._monitoring_service
    
    def _initialize_graph(self) -> None:
        """Initialize the LangGraph workflow"""
        
        # Create the state graph using dict for now (LangGraph compatibility)
        workflow = StateGraph(dict)
        
        # Add all stages as nodes
        stage_names = self.config.get_stage_names()
        for stage_name in stage_names:
            workflow.add_node(stage_name, self._create_stage_node(stage_name))
        
        # Add edges between stages (sequential flow for now)
        for i in range(len(stage_names) - 1):
            workflow.add_edge(stage_names[i], stage_names[i + 1])
        
        # Set entry point and compile
        workflow.set_entry_point(stage_names[0])
        workflow.add_edge(stage_names[-1], END)
        
        self.graph = workflow.compile()
    
    def _create_stage_node(self, stage_name: str):
        """Create a node function for a specific stage"""
        
        async def stage_node(state: dict) -> dict:
            """Execute a specific stage"""
            
            # Convert dict to AgentState
            agent_state = AgentState(**state)
            
            stage_config = self.config.get_stage_by_name(stage_name)
            if not stage_config:
                # Create a placeholder stage result
                result = StageResult(
                    stage_name=stage_name,
                    status=StageStatus.FAILED,
                    started_at=datetime.utcnow(),
                    error_message=f"Stage configuration not found: {stage_name}"
                )
                agent_state.add_stage_result(result)
                return agent_state.model_dump()
            
            # Update context
            agent_state.context.current_stage = stage_name
            agent_state.context.execution_mode = stage_config.mode
            
            try:
                # Check if we have a specific stage implementation
                stage_class = stage_registry.get_stage_class(stage_name)
                
                if stage_class:
                    # Use the specific stage implementation
                    stage_instance = stage_class(stage_config, self.ability_router)
                    stage_result = await stage_instance.execute(agent_state)
                else:
                    # Fallback to generic stage logic (for stages not yet implemented)
                    stage_result = StageResult(
                        stage_name=stage_name,
                        status=StageStatus.RUNNING,
                        started_at=datetime.utcnow()
                    )
                    
                    # Execute generic stage logic
                    await self._execute_stage_logic(stage_config, agent_state, stage_result)
                    
                    # Mark stage as completed
                    stage_result.status = StageStatus.COMPLETED
                    stage_result.completed_at = datetime.utcnow()
                    stage_result.execution_time_ms = int(
                        (stage_result.completed_at - stage_result.started_at).total_seconds() * 1000
                    )
                
                agent_state.add_stage_result(stage_result)
                
                # Update stage index
                current_index = self.config.get_stage_names().index(stage_name)
                agent_state.current_stage_index = current_index + 1
                
                # Mark workflow complete if this is the last stage
                if current_index == len(self.config.stages) - 1:
                    agent_state.mark_complete()
                
            except Exception as e:
                # Handle stage execution error
                stage_result = StageResult(
                    stage_name=stage_name,
                    status=StageStatus.FAILED,
                    started_at=datetime.utcnow(),
                    completed_at=datetime.utcnow(),
                    error_message=str(e)
                )
                agent_state.add_stage_result(stage_result)
                agent_state.record_error(str(e))
            
            # Update state in manager
            self.state_manager.update_state(agent_state.context.session_id, agent_state)
            
            return agent_state.dict()
        
        return stage_node
    
    async def _execute_stage_logic(self, stage_config, state: AgentState, stage_result: StageResult) -> None:
        """Execute the logic for a specific stage"""
        
        # For now, execute all abilities in the stage
        abilities_executed = []
        mcp_calls = []
        
        for ability_config in stage_config.abilities:
            try:
                # Prepare parameters
                parameters = {
                    "ticket_id": state.payload.ticket_id,
                    "customer_name": state.payload.customer_name,
                    "query": state.payload.query,
                    "stage": stage_config.name
                }
                parameters.update(ability_config.parameters)
                
                # Execute ability
                result = await self.ability_router.execute_ability(ability_config, parameters)
                
                abilities_executed.append(ability_config.name)
                mcp_calls.append({
                    "ability": ability_config.name,
                    "server_type": ability_config.server_type.value,
                    "success": result.get("success", False),
                    "execution_time_ms": result.get("execution_time_ms", 0)
                })
                
                # Update payload with results
                self._update_payload_with_result(state, ability_config.name, result)
                
                # Add processing note
                if result.get("success"):
                    state.payload.add_stage_note(
                        stage_config.name, 
                        f"Successfully executed {ability_config.name}"
                    )
                else:
                    state.payload.add_stage_note(
                        stage_config.name, 
                        f"Failed to execute {ability_config.name}: {result.get('error', 'Unknown error')}"
                    )
                    
            except Exception as e:
                mcp_calls.append({
                    "ability": ability_config.name,
                    "server_type": ability_config.server_type.value,
                    "success": False,
                    "error": str(e)
                })
                state.payload.add_stage_note(
                    stage_config.name, 
                    f"Exception in {ability_config.name}: {str(e)}"
                )
        
        # Update stage result
        stage_result.abilities_executed = abilities_executed
        stage_result.mcp_calls = mcp_calls
    
    def _update_payload_with_result(self, state: AgentState, ability_name: str, result: Dict[str, Any]) -> None:
        """Update payload with ability execution result"""
        if result.get("success") and "result" in result:
            ability_result = result["result"]
            
            # Map ability names to payload fields
            field_mapping = {
                "accept_payload": None,  # No field update needed
                "parse_request_text": "parsed_request",
                "extract_entities": "extracted_entities",
                "normalize_fields": "normalized_fields", 
                "enrich_records": "enriched_records",
                "add_flags_calculations": "flags_calculations",
                "clarify_question": "clarification_questions",
                "extract_answer": "customer_answers",
                "store_answer": None,  # State management
                "knowledge_base_search": "knowledge_base_results",
                "store_data": None,  # State management
                "solution_evaluation": "solution_scores",
                "escalation_decision": "escalation_decision",
                "update_payload": None,  # State management
                "update_ticket": "ticket_updates",
                "close_ticket": "ticket_updates",
                "response_generation": "generated_response",
                "execute_api_calls": "api_call_results",
                "trigger_notifications": "notification_results",
                "output_payload": None  # No field update needed
            }
            
            field_name = field_mapping.get(ability_name)
            if field_name:
                setattr(state.payload, field_name, ability_result)
    
    async def run(self, payload: CustomerPayload, session_id: Optional[str] = None) -> AgentState:
        """Run the complete customer support workflow"""
        
        if not session_id:
            session_id = str(uuid.uuid4())
        
        start_time = time.time()
        
        # Log session start
        if self.logger:
            self.logger.stage_start(
                stage="SESSION",
                customer_id=payload.customer_name,
                session_id=session_id,
                customer_query=payload.query,
                priority=payload.priority
            )
        
        # Start session tracking
        if self.metrics_collector:
            self.metrics_collector.start_session(session_id, payload.customer_name)
        
        try:
            # Create initial state
            initial_state = self.state_manager.create_state(payload, session_id)
            
            # Execute the workflow (convert to dict for LangGraph)
            final_state_dict = await self.graph.ainvoke(initial_state.model_dump())
            
            # Convert back to AgentState
            final_state = AgentState(**final_state_dict)
            
            # Mark workflow as complete if all stages finished successfully
            completed_stages = len(final_state.stage_results)
            total_stages = len(self.config.stages)
            
            if completed_stages >= total_stages and final_state.error_count == 0:
                final_state.mark_complete()
            
            # Determine success (if no errors and workflow completed)
            success = final_state.is_complete and final_state.error_count == 0
            
            # Log session completion
            session_duration_ms = (time.time() - start_time) * 1000
            if self.logger:
                self.logger.stage_complete(
                    stage="SESSION",
                    customer_id=payload.customer_name,
                    session_id=session_id,
                    execution_time_ms=session_duration_ms,
                    success=success,
                    stages_completed=len(final_state.stage_results)
                )
            
            # End session tracking
            if self.metrics_collector:
                self.metrics_collector.end_session(session_id, success)
            
            return final_state
            
        except Exception as e:
            session_duration_ms = (time.time() - start_time) * 1000
            
            # Log session error
            if self.logger:
                self.logger.stage_error(
                    stage="SESSION",
                    customer_id=payload.customer_name,
                    session_id=session_id,
                    error=e,
                    execution_time_ms=session_duration_ms
                )
            
            # End session with failure
            if self.metrics_collector:
                self.metrics_collector.end_session(session_id, False)
                self.metrics_collector.record_error("session_execution", critical=True)
            
            raise
    
    async def resume(self, session_id: str) -> Optional[AgentState]:
        """Resume a paused workflow"""
        state = self.state_manager.get_state(session_id)
        if not state or state.is_complete:
            return None
        
        # Continue from current stage
        final_state_dict = await self.graph.ainvoke(state.model_dump())
        final_state = AgentState(**final_state_dict)
        return final_state
    
    def get_status(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Get current status of a workflow"""
        state = self.state_manager.get_state(session_id)
        if not state:
            return None
        
        return {
            "session_id": session_id,
            "current_stage": state.context.current_stage,
            "stage_index": state.current_stage_index,
            "total_stages": len(self.config.stages),
            "is_complete": state.is_complete,
            "requires_human_input": state.requires_human_input,
            "escalated": state.escalated,
            "error_count": state.error_count,
            "last_error": state.last_error,
            "started_at": state.workflow_started_at.isoformat(),
            "completed_at": state.workflow_completed_at.isoformat() if state.workflow_completed_at else None
        }
