"""
UPDATE Stage - Update and close ticket (Deterministic)
"""

import asyncio
from datetime import datetime
from typing import Dict, Any

from ..core.stages import StageBase
from ..models.state import AgentState, StageResult, StageStatus


class UpdateStage(StageBase):
    """Stage 8: UPDATE - Update and close ticket (Deterministic)"""
    
    async def execute(self, state: AgentState) -> StageResult:
        """Execute the UPDATE stage logic"""
        
        stage_result = StageResult(
            stage_name="UPDATE",
            status=StageStatus.RUNNING,
            started_at=datetime.utcnow()
        )
        
        try:
            # Execute both abilities in sequence (deterministic)
            update_result = await self._update_ticket(state)
            close_result = await self._close_ticket(state)
            
            abilities_executed = []
            mcp_calls = []
            
            # Process update_ticket result
            if update_result["success"]:
                abilities_executed.append("update_ticket")
                
                # Merge ticket updates into the main update tracking
                if not state.payload.ticket_updates:
                    state.payload.ticket_updates = {}
                state.payload.ticket_updates.update(update_result["result"])
                
                mcp_calls.append({
                    "ability": "update_ticket",
                    "server_type": "atlas",
                    "success": True,
                    "execution_time_ms": update_result.get("execution_time_ms", 0)
                })
                
                state.payload.add_stage_note("UPDATE", "Ticket updated successfully")
            else:
                mcp_calls.append({
                    "ability": "update_ticket",
                    "server_type": "atlas",
                    "success": False,
                    "error": update_result.get("error", "Ticket update failed")
                })
            
            # Process close_ticket result (only if update succeeded or workflow is complete)
            should_close = update_result["success"] and self._should_close_ticket(state)
            
            if should_close:
                if close_result["success"]:
                    abilities_executed.append("close_ticket")
                    
                    # Update ticket status
                    if not state.payload.ticket_updates:
                        state.payload.ticket_updates = {}
                    state.payload.ticket_updates.update(close_result["result"])
                    
                    mcp_calls.append({
                        "ability": "close_ticket",
                        "server_type": "atlas",
                        "success": True,
                        "execution_time_ms": close_result.get("execution_time_ms", 0)
                    })
                    
                    state.payload.add_stage_note("UPDATE", "Ticket closed successfully")
                else:
                    mcp_calls.append({
                        "ability": "close_ticket",
                        "server_type": "atlas",
                        "success": False,
                        "error": close_result.get("error", "Ticket closure failed")
                    })
            else:
                state.payload.add_stage_note("UPDATE", "Ticket kept open - requires further action")
            
            # Update stage result
            stage_result.abilities_executed = abilities_executed
            stage_result.mcp_calls = mcp_calls
            
            # Mark as completed if update succeeded
            if "update_ticket" in abilities_executed:
                stage_result.status = StageStatus.COMPLETED
            else:
                stage_result.status = StageStatus.FAILED
                stage_result.error_message = "Ticket update failed"
                state.record_error("UPDATE stage: Ticket update failed")
                
        except Exception as e:
            stage_result.status = StageStatus.FAILED
            stage_result.error_message = str(e)
            state.record_error(f"UPDATE stage exception: {str(e)}")
        
        finally:
            stage_result.completed_at = datetime.utcnow()
            stage_result.execution_time_ms = int(
                (stage_result.completed_at - stage_result.started_at).total_seconds() * 1000
            )
        
        return stage_result
    
    async def _update_ticket(self, state: AgentState) -> Dict[str, Any]:
        """Update ticket with current resolution progress (ATLAS server)"""
        
        start_time = datetime.utcnow()
        
        try:
            # Determine ticket status based on workflow progress
            new_status = await self._determine_ticket_status(state)
            
            # Determine priority adjustments
            new_priority = await self._determine_priority_updates(state)
            
            # Build comprehensive update notes
            update_notes = await self._build_update_notes(state)
            
            # Calculate resolution progress
            progress_percentage = await self._calculate_resolution_progress(state)
            
            # Prepare ticket update data
            ticket_updates = {
                "ticket_id": state.payload.ticket_id,
                "status": new_status,
                "priority": new_priority,
                "progress_percentage": progress_percentage,
                "updated_at": datetime.utcnow().isoformat(),
                "resolution_notes": update_notes,
                "stage_completed": "UPDATE",
                "escalated": state.escalated,
                "requires_human_input": state.requires_human_input,
                "estimated_completion": await self._estimate_completion_time(state)
            }
            
            # Add assignment information
            if state.escalated:
                ticket_updates["assigned_to"] = "human_agent"
                ticket_updates["escalation_reason"] = self._get_escalation_reason(state)
            else:
                ticket_updates["assigned_to"] = "automated_system"
            
            execution_time = (datetime.utcnow() - start_time).total_seconds() * 1000
            
            return {
                "success": True,
                "result": ticket_updates,
                "execution_time_ms": execution_time,
                "server_type": "atlas",
                "ability": "update_ticket"
            }
            
        except Exception as e:
            execution_time = (datetime.utcnow() - start_time).total_seconds() * 1000
            return {
                "success": False,
                "error": str(e),
                "execution_time_ms": execution_time,
                "server_type": "atlas",
                "ability": "update_ticket"
            }
    
    async def _close_ticket(self, state: AgentState) -> Dict[str, Any]:
        """Close ticket if resolution is complete (ATLAS server)"""
        
        start_time = datetime.utcnow()
        
        try:
            # Determine closure reason
            closure_reason = await self._determine_closure_reason(state)
            
            # Check if ticket can be closed
            can_close = await self._can_close_ticket(state)
            
            if not can_close:
                execution_time = (datetime.utcnow() - start_time).total_seconds() * 1000
                return {
                    "success": False,
                    "error": "Ticket cannot be closed - requires further action",
                    "execution_time_ms": execution_time,
                    "server_type": "atlas",
                    "ability": "close_ticket"
                }
            
            # Prepare closure data
            closure_data = {
                "ticket_id": state.payload.ticket_id,
                "status": "closed",
                "closure_reason": closure_reason,
                "closed_at": datetime.utcnow().isoformat(),
                "resolution_time_minutes": await self._calculate_total_resolution_time(state),
                "customer_notified": True,
                "satisfaction_survey_sent": True,
                "final_notes": await self._generate_final_notes(state)
            }
            
            # Add resolution metrics
            closure_data["resolution_metrics"] = {
                "stages_completed": len(state.stage_results),
                "total_execution_time_ms": sum(r.execution_time_ms or 0 for r in state.stage_results),
                "escalated": state.escalated,
                "automated_resolution": not state.escalated and not state.requires_human_input,
                "customer_tier": state.payload.enriched_records.get("customer_tier") if state.payload.enriched_records else "standard"
            }
            
            execution_time = (datetime.utcnow() - start_time).total_seconds() * 1000
            
            return {
                "success": True,
                "result": closure_data,
                "execution_time_ms": execution_time,
                "server_type": "atlas",
                "ability": "close_ticket"
            }
            
        except Exception as e:
            execution_time = (datetime.utcnow() - start_time).total_seconds() * 1000
            return {
                "success": False,
                "error": str(e),
                "execution_time_ms": execution_time,
                "server_type": "atlas",
                "ability": "close_ticket"
            }
    
    async def _determine_ticket_status(self, state: AgentState) -> str:
        """Determine appropriate ticket status based on current state"""
        
        if state.escalated:
            return "escalated"
        elif state.requires_human_input:
            return "pending_customer_response"
        elif state.is_complete:
            return "resolved"
        else:
            return "in_progress"
    
    async def _determine_priority_updates(self, state: AgentState) -> str:
        """Determine if priority should be adjusted"""
        
        # Check for priority boost flags
        flags = state.payload.flags_calculations or {"flags": {}}
        if flags.get("flags", {}).get("priority_boost", False):
            # Boost priority if not already at max
            current_priority = state.payload.priority.value
            if current_priority == "medium":
                return "high"
            elif current_priority == "low":
                return "medium"
        
        # Check for escalation that should increase priority
        if state.escalated and state.payload.priority.value != "critical":
            return "high"
        
        return state.payload.priority.value
    
    async def _build_update_notes(self, state: AgentState) -> str:
        """Build comprehensive update notes from all processing"""
        
        notes = []
        
        # Add intent and entity information
        if state.payload.parsed_request:
            intent = state.payload.parsed_request.get("structured_data", {}).get("intent", "")
            if intent:
                notes.append(f"Detected intent: {intent}")
        
        # Add knowledge base findings
        if state.payload.knowledge_base_results:
            kb_count = len(state.payload.knowledge_base_results)
            notes.append(f"Found {kb_count} relevant knowledge base articles")
        
        # Add decision information
        if state.payload.solution_scores:
            strategy = state.payload.solution_scores.get("final_resolution_strategy", "")
            if strategy:
                notes.append(f"Resolution strategy: {strategy}")
        
        # Add escalation information
        if state.escalated:
            notes.append("Ticket escalated to human agent")
        
        # Add customer interaction notes
        if state.payload.clarification_questions:
            notes.append(f"Requested {len(state.payload.clarification_questions)} clarification questions")
        
        if state.payload.customer_answers:
            notes.append("Received customer responses")
        
        return "; ".join(notes) if notes else "Standard processing completed"
    
    async def _calculate_resolution_progress(self, state: AgentState) -> int:
        """Calculate percentage of resolution progress"""
        
        total_stages = 11  # Total workflow stages
        completed_stages = len([r for r in state.stage_results if r.status.value == "completed"])
        
        base_progress = int((completed_stages / total_stages) * 100)
        
        # Adjust for workflow state
        if state.is_complete:
            return 100
        elif state.escalated:
            return min(base_progress + 10, 90)  # Escalated tickets show 90% max
        elif state.requires_human_input:
            return min(base_progress, 80)  # Waiting for input shows 80% max
        
        return base_progress
    
    async def _estimate_completion_time(self, state: AgentState) -> str:
        """Estimate completion time based on current state"""
        
        if state.is_complete:
            return "completed"
        
        flags = state.payload.flags_calculations or {"calculations": {}}
        estimated_time = flags.get("calculations", {}).get("estimated_resolution_time", 60)
        
        # Adjust based on current state
        if state.escalated:
            estimated_time *= 2  # Escalated tickets take longer
        elif state.requires_human_input:
            estimated_time += 30  # Add time for human response
        
        if estimated_time <= 60:
            return f"{estimated_time} minutes"
        else:
            hours = estimated_time // 60
            minutes = estimated_time % 60
            return f"{hours}h {minutes}m" if minutes > 0 else f"{hours}h"
    
    def _should_close_ticket(self, state: AgentState) -> bool:
        """Determine if ticket should be closed"""
        
        # Don't close if escalated or requires human input
        if state.escalated or state.requires_human_input:
            return False
        
        # Close if workflow is complete and auto-resolvable
        if state.is_complete:
            flags = state.payload.flags_calculations or {"flags": {}}
            return flags.get("flags", {}).get("auto_resolvable", False)
        
        return False
    
    async def _determine_closure_reason(self, state: AgentState) -> str:
        """Determine reason for ticket closure"""
        
        if state.payload.solution_scores:
            strategy = state.payload.solution_scores.get("final_resolution_strategy", "")
            if strategy == "auto_resolve":
                return "automated_resolution"
        
        return "resolved"
    
    async def _can_close_ticket(self, state: AgentState) -> bool:
        """Check if ticket can be closed"""
        
        # Must be complete workflow
        if not state.is_complete:
            return False
        
        # Cannot close escalated or pending tickets
        if state.escalated or state.requires_human_input:
            return False
        
        # Must have solution or response
        if not state.payload.generated_response and not state.payload.knowledge_base_results:
            return False
        
        return True
    
    async def _calculate_total_resolution_time(self, state: AgentState) -> int:
        """Calculate total resolution time in minutes"""
        
        if state.workflow_completed_at and state.workflow_started_at:
            delta = state.workflow_completed_at - state.workflow_started_at
            return int(delta.total_seconds() / 60)
        
        return 0
    
    async def _generate_final_notes(self, state: AgentState) -> str:
        """Generate final resolution notes"""
        
        notes = []
        
        # Add resolution type
        if state.escalated:
            notes.append("Escalated to human agent for resolution")
        else:
            notes.append("Resolved through automated workflow")
        
        # Add key metrics
        total_time = await self._calculate_total_resolution_time(state)
        notes.append(f"Total resolution time: {total_time} minutes")
        
        # Add customer information
        enriched = state.payload.enriched_records or {}
        customer_tier = enriched.get("customer_tier", "standard")
        notes.append(f"Customer tier: {customer_tier}")
        
        return "; ".join(notes)
    
    def _get_escalation_reason(self, state: AgentState) -> str:
        """Get escalation reason from decision stage"""
        
        if state.payload.solution_scores:
            return state.payload.solution_scores.get("escalation_reasoning", "Complex issue requiring human expertise")
        
        return "Standard escalation criteria met"
