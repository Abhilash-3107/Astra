"""
Stage 11: COMPLETE - Output final payload and finalize workflow (Deterministic)
"""

import asyncio
from datetime import datetime
from typing import Dict, Any

from ..core.stages import StageBase
from ..models.state import AgentState, StageResult, StageStatus


class CompleteStage(StageBase):
    """Stage 11: COMPLETE - Output final payload and finalize workflow (Deterministic)"""
    
    async def execute(self, state: AgentState) -> StageResult:
        """Execute the COMPLETE stage logic"""
        
        stage_result = StageResult(
            stage_name="COMPLETE",
            status=StageStatus.RUNNING,
            started_at=datetime.utcnow()
        )
        
        try:
            # Output the final payload
            output_result = await self._output_payload(state)
            
            abilities_executed = []
            mcp_calls = []
            
            if output_result["success"]:
                abilities_executed.append("output_payload")
                
                mcp_calls.append({
                    "ability": "output_payload",
                    "server_type": "state",
                    "success": True,
                    "execution_time_ms": output_result.get("execution_time_ms", 0)
                })
                
                # Finalize the workflow state
                self._finalize_workflow_state(state)
                
                stage_result.status = StageStatus.COMPLETED
                state.payload.add_stage_note("COMPLETE", "Workflow completed successfully")
                
            else:
                mcp_calls.append({
                    "ability": "output_payload",
                    "server_type": "state",
                    "success": False,
                    "error": output_result.get("error", "Payload output failed")
                })
                
                stage_result.status = StageStatus.FAILED
                stage_result.error_message = output_result.get("error", "Failed to output final payload")
                state.record_error(stage_result.error_message)
            
            # Update stage result
            stage_result.abilities_executed = abilities_executed
            stage_result.mcp_calls = mcp_calls
                
        except Exception as e:
            stage_result.status = StageStatus.FAILED
            stage_result.error_message = str(e)
            state.record_error(f"COMPLETE stage exception: {str(e)}")
        
        finally:
            stage_result.completed_at = datetime.utcnow()
            stage_result.execution_time_ms = int(
                (stage_result.completed_at - stage_result.started_at).total_seconds() * 1000
            )
        
        return stage_result
    
    async def _output_payload(self, state: AgentState) -> Dict[str, Any]:
        """Output the final processed payload"""
        
        # Prepare the final output payload
        parameters = {
            "session_id": state.context.session_id,
            "customer_name": state.payload.customer_name,
            "ticket_id": state.payload.ticket_id,
            "final_payload": {
                "workflow_completed": state.is_complete,
                "escalated": state.escalated,
                "requires_human_input": state.requires_human_input,
                "generated_response": state.payload.generated_response,
                "solution_scores": state.payload.solution_scores,
                "knowledge_base_results": state.payload.knowledge_base_results,
                "api_call_results": state.payload.api_call_results,
                "notification_results": state.payload.notification_results,
                "processing_notes": state.payload.processing_notes,
                "stage_history": state.payload.stage_history,
                "total_stages_completed": len(state.stage_results),
                "total_execution_time_ms": sum(
                    result.execution_time_ms or 0 for result in state.stage_results
                ),
                "workflow_started_at": state.workflow_started_at.isoformat(),
                "workflow_completed_at": datetime.utcnow().isoformat()
            }
        }
        
        # Execute via ability router
        from ..models.config import AbilityConfig, MCPServerType
        ability_config = AbilityConfig(
            name="output_payload",
            server_type=MCPServerType.STATE,
            parameters={}
        )
        
        result = await self.ability_router.execute_ability(ability_config, parameters)
        return result
    
    def _finalize_workflow_state(self, state: AgentState) -> None:
        """Finalize the workflow state and add completion metadata"""
        
        # Mark the payload as processed
        state.payload.mark_stage_complete("COMPLETE")
        
        # Add final processing summary
        total_duration = (datetime.utcnow() - state.workflow_started_at).total_seconds() * 1000
        
        completion_summary = {
            "completion_timestamp": datetime.utcnow().isoformat(),
            "total_stages_executed": len(state.stage_results),
            "total_workflow_duration_ms": int(total_duration),
            "successful_stages": len([r for r in state.stage_results if r.status == StageStatus.COMPLETED]),
            "failed_stages": len([r for r in state.stage_results if r.status == StageStatus.FAILED]),
            "workflow_success": state.is_complete and state.error_count == 0,
            "escalation_triggered": state.escalated,
            "human_input_required": state.requires_human_input,
            "final_resolution_provided": bool(state.payload.generated_response)
        }
        
        state.payload.add_stage_note(
            "COMPLETE", 
            f"Workflow finalized: {completion_summary['successful_stages']}/{completion_summary['total_stages_executed']} stages successful"
        )
        
        # Store completion summary in audit trail
        if not hasattr(state.payload, 'audit_trail'):
            state.payload.audit_trail = []
            
        state.payload.audit_trail.append({
            "stage": "COMPLETE",
            "timestamp": datetime.utcnow().isoformat(),
            "event": "workflow_completion",
            "summary": completion_summary
        })
