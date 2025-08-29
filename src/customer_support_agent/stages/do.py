"""
Stage 10: DO - Execute API calls and trigger notifications (Deterministic)
"""

import asyncio
from datetime import datetime
from typing import Dict, Any

from ..core.stages import StageBase
from ..models.state import AgentState, StageResult, StageStatus


class DoStage(StageBase):
    """Stage 10: DO - Execute API calls and trigger notifications (Deterministic)"""
    
    async def execute(self, state: AgentState) -> StageResult:
        """Execute the DO stage logic"""
        
        stage_result = StageResult(
            stage_name="DO",
            status=StageStatus.RUNNING,
            started_at=datetime.utcnow()
        )
        
        try:
            # Execute API calls if needed
            api_result = await self._execute_api_calls(state)
            
            # Trigger notifications
            notifications_result = await self._trigger_notifications(state)
            
            abilities_executed = []
            mcp_calls = []
            
            # Process API calls result
            if api_result["success"]:
                abilities_executed.append("execute_api_calls")
                state.payload.api_call_results = api_result["result"]
                
                mcp_calls.append({
                    "ability": "execute_api_calls",
                    "server_type": "atlas",
                    "success": True,
                    "execution_time_ms": api_result.get("execution_time_ms", 0)
                })
                
                call_count = len(api_result["result"]) if isinstance(api_result["result"], list) else 1
                state.payload.add_stage_note("DO", f"Executed {call_count} API calls successfully")
            else:
                mcp_calls.append({
                    "ability": "execute_api_calls",
                    "server_type": "atlas",
                    "success": False,
                    "error": api_result.get("error", "API execution failed")
                })
            
            # Process notifications result
            if notifications_result["success"]:
                abilities_executed.append("trigger_notifications")
                state.payload.notification_results = notifications_result["result"]
                
                mcp_calls.append({
                    "ability": "trigger_notifications",
                    "server_type": "atlas",
                    "success": True,
                    "execution_time_ms": notifications_result.get("execution_time_ms", 0)
                })
                
                notification_count = len(notifications_result["result"]) if isinstance(notifications_result["result"], list) else 1
                state.payload.add_stage_note("DO", f"Sent {notification_count} notifications successfully")
            else:
                mcp_calls.append({
                    "ability": "trigger_notifications",
                    "server_type": "atlas",
                    "success": False,
                    "error": notifications_result.get("error", "Notification sending failed")
                })
            
            # Update stage result
            stage_result.abilities_executed = abilities_executed
            stage_result.mcp_calls = mcp_calls
            
            # Mark as completed if at least one ability succeeded
            if abilities_executed:
                stage_result.status = StageStatus.COMPLETED
                state.payload.add_stage_note("DO", f"Completed with {len(abilities_executed)} successful actions")
            else:
                stage_result.status = StageStatus.FAILED
                stage_result.error_message = "All execution activities failed"
                state.record_error("DO stage: All activities failed")
                
        except Exception as e:
            stage_result.status = StageStatus.FAILED
            stage_result.error_message = str(e)
            state.record_error(f"DO stage exception: {str(e)}")
        
        finally:
            stage_result.completed_at = datetime.utcnow()
            stage_result.execution_time_ms = int(
                (stage_result.completed_at - stage_result.started_at).total_seconds() * 1000
            )
        
        return stage_result
    
    async def _execute_api_calls(self, state: AgentState) -> Dict[str, Any]:
        """Execute required API calls based on ticket resolution"""
        
        # Prepare parameters for API execution
        parameters = {
            "ticket_id": state.payload.ticket_id,
            "customer_name": state.payload.customer_name,
            "resolution_context": {
                "stage_results": len(state.stage_results),
                "escalated": state.escalated,
                "requires_human_input": state.requires_human_input,
                "solution_scores": state.payload.solution_scores,
                "knowledge_base_results": state.payload.knowledge_base_results
            }
        }
        
        # Execute via ability router
        from ..models.config import AbilityConfig, MCPServerType
        ability_config = AbilityConfig(
            name="execute_api_calls",
            server_type=MCPServerType.ATLAS,
            parameters={}
        )
        
        result = await self.ability_router.execute_ability(ability_config, parameters)
        return result
    
    async def _trigger_notifications(self, state: AgentState) -> Dict[str, Any]:
        """Trigger appropriate notifications to customer and internal teams"""
        
        # Prepare parameters for notification sending
        parameters = {
            "customer_name": state.payload.customer_name,
            "customer_email": state.payload.email,
            "ticket_id": state.payload.ticket_id,
            "priority": state.payload.priority.value,
            "notification_context": {
                "escalated": state.escalated,
                "resolution_status": "resolved" if state.is_complete else "in_progress",
                "generated_response": state.payload.generated_response,
                "requires_human_input": state.requires_human_input
            }
        }
        
        # Execute via ability router
        from ..models.config import AbilityConfig, MCPServerType
        ability_config = AbilityConfig(
            name="trigger_notifications",
            server_type=MCPServerType.ATLAS,
            parameters={}
        )
        
        result = await self.ability_router.execute_ability(ability_config, parameters)
        return result
