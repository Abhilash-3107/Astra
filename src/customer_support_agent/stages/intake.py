"""
INTAKE Stage - Accept and validate incoming customer payload
"""

import asyncio
from datetime import datetime
from typing import Dict, Any

from ..core.stages import StageBase
from ..models.state import AgentState, StageResult, StageStatus
from ..models.payload import CustomerPayload, TicketPriority


class IntakeStage(StageBase):
    """Stage 1: INTAKE - Accept and validate customer payload"""
    
    async def execute(self, state: AgentState) -> StageResult:
        """Execute the INTAKE stage logic"""
        
        stage_result = StageResult(
            stage_name="INTAKE",
            status=StageStatus.RUNNING,
            started_at=datetime.utcnow()
        )
        
        try:
            # Execute the accept_payload ability
            result = await self._accept_payload(state)
            
            if result["success"]:
                stage_result.abilities_executed = ["accept_payload"]
                stage_result.status = StageStatus.COMPLETED
                
                # Add processing note
                state.payload.add_stage_note(
                    "INTAKE", 
                    f"Payload accepted for customer {state.payload.customer_name}"
                )
                
                # Create audit log entry
                audit_entry = {
                    "timestamp": datetime.utcnow().isoformat(),
                    "stage": "INTAKE",
                    "customer_name": state.payload.customer_name,
                    "ticket_id": state.payload.ticket_id,
                    "priority": state.payload.priority.value,
                    "query_length": len(state.payload.query),
                    "validation_status": "passed"
                }
                
                # Store audit information (could be extended to external audit system)
                if not hasattr(state.payload, 'audit_trail'):
                    state.payload.audit_trail = []
                state.payload.audit_trail.append(audit_entry)
                
            else:
                stage_result.status = StageStatus.FAILED
                stage_result.error_message = result.get("error", "Payload validation failed")
                state.record_error(stage_result.error_message)
                
        except Exception as e:
            stage_result.status = StageStatus.FAILED
            stage_result.error_message = str(e)
            state.record_error(str(e))
        
        finally:
            stage_result.completed_at = datetime.utcnow()
            stage_result.execution_time_ms = int(
                (stage_result.completed_at - stage_result.started_at).total_seconds() * 1000
            )
        
        return stage_result
    
    async def _accept_payload(self, state: AgentState) -> Dict[str, Any]:
        """Accept and validate the customer payload"""
        
        payload = state.payload
        validation_errors = []
        
        # Validate required fields
        if not payload.customer_name or len(payload.customer_name.strip()) == 0:
            validation_errors.append("Customer name is required")
            
        if not payload.email or "@" not in payload.email:
            validation_errors.append("Valid email address is required")
            
        if not payload.query or len(payload.query.strip()) < 10:
            validation_errors.append("Query must be at least 10 characters")
            
        if not payload.ticket_id or len(payload.ticket_id.strip()) == 0:
            validation_errors.append("Ticket ID is required")
            
        # Validate priority
        if payload.priority not in [TicketPriority.LOW, TicketPriority.MEDIUM, TicketPriority.HIGH, TicketPriority.CRITICAL]:
            validation_errors.append("Invalid priority level")
        
        # Check for suspicious content (basic filtering)
        suspicious_patterns = ["spam", "test test test", "xxxxxxx"]
        query_lower = payload.query.lower()
        for pattern in suspicious_patterns:
            if pattern in query_lower:
                validation_errors.append(f"Suspicious content detected: {pattern}")
        
        if validation_errors:
            return {
                "success": False,
                "error": "; ".join(validation_errors),
                "validation_errors": validation_errors
            }
        
        # Payload is valid
        return {
            "success": True,
            "message": "Payload accepted and validated",
            "validation_status": "passed",
            "processed_at": datetime.utcnow().isoformat()
        }
