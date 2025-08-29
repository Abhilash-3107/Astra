"""
PREPARE Stage - Normalize fields, enrich records, and calculate flags
"""

import asyncio
from datetime import datetime, timedelta
from typing import Dict, Any
import re

from ..core.stages import StageBase
from ..models.state import AgentState, StageResult, StageStatus
from ..models.payload import TicketPriority


class PrepareStage(StageBase):
    """Stage 3: PREPARE - Normalize, enrich and calculate flags (Deterministic)"""
    
    async def execute(self, state: AgentState) -> StageResult:
        """Execute the PREPARE stage logic"""
        
        stage_result = StageResult(
            stage_name="PREPARE",
            status=StageStatus.RUNNING,
            started_at=datetime.utcnow()
        )
        
        try:
            # Execute all three abilities in sequence (deterministic)
            normalize_result = await self._normalize_fields(state)
            enrich_result = await self._enrich_records(state)
            flags_result = await self._add_flags_calculations(state)
            
            abilities_executed = []
            mcp_calls = []
            
            # Process normalize_fields result
            if normalize_result["success"]:
                abilities_executed.append("normalize_fields")
                state.payload.normalized_fields = normalize_result["result"]
                
                mcp_calls.append({
                    "ability": "normalize_fields",
                    "server_type": "common",
                    "success": True,
                    "execution_time_ms": normalize_result.get("execution_time_ms", 0)
                })
                
                state.payload.add_stage_note("PREPARE", "Fields normalized successfully")
            else:
                mcp_calls.append({
                    "ability": "normalize_fields",
                    "server_type": "common", 
                    "success": False,
                    "error": normalize_result.get("error", "Normalization failed")
                })
            
            # Process enrich_records result
            if enrich_result["success"]:
                abilities_executed.append("enrich_records")
                state.payload.enriched_records = enrich_result["result"]
                
                mcp_calls.append({
                    "ability": "enrich_records",
                    "server_type": "atlas",
                    "success": True,
                    "execution_time_ms": enrich_result.get("execution_time_ms", 0)
                })
                
                customer_tier = enrich_result["result"].get("customer_tier", "standard")
                state.payload.add_stage_note("PREPARE", f"Records enriched - Customer tier: {customer_tier}")
            else:
                mcp_calls.append({
                    "ability": "enrich_records",
                    "server_type": "atlas",
                    "success": False,
                    "error": enrich_result.get("error", "Enrichment failed")
                })
            
            # Process add_flags_calculations result
            if flags_result["success"]:
                abilities_executed.append("add_flags_calculations")
                state.payload.flags_calculations = flags_result["result"]
                
                mcp_calls.append({
                    "ability": "add_flags_calculations",
                    "server_type": "common",
                    "success": True,
                    "execution_time_ms": flags_result.get("execution_time_ms", 0)
                })
                
                sla_risk = flags_result["result"]["flags"].get("sla_risk", "unknown")
                state.payload.add_stage_note("PREPARE", f"Flags calculated - SLA risk: {sla_risk}")
            else:
                mcp_calls.append({
                    "ability": "add_flags_calculations",
                    "server_type": "common",
                    "success": False,
                    "error": flags_result.get("error", "Flag calculation failed")
                })
            
            # Update stage result
            stage_result.abilities_executed = abilities_executed
            stage_result.mcp_calls = mcp_calls
            
            # Mark as completed if at least one ability succeeded
            if abilities_executed:
                stage_result.status = StageStatus.COMPLETED
            else:
                stage_result.status = StageStatus.FAILED
                stage_result.error_message = "All preparation abilities failed"
                state.record_error("PREPARE stage: All abilities failed")
                
        except Exception as e:
            stage_result.status = StageStatus.FAILED
            stage_result.error_message = str(e)
            state.record_error(f"PREPARE stage exception: {str(e)}")
        
        finally:
            stage_result.completed_at = datetime.utcnow()
            stage_result.execution_time_ms = int(
                (stage_result.completed_at - stage_result.started_at).total_seconds() * 1000
            )
        
        return stage_result
    
    async def _normalize_fields(self, state: AgentState) -> Dict[str, Any]:
        """Normalize data fields (COMMON server)"""
        
        start_time = datetime.utcnow()
        
        try:
            payload = state.payload
            
            # Normalize customer name (title case, trim whitespace)
            normalized_name = payload.customer_name.strip().title()
            
            # Normalize email (lowercase, trim)
            normalized_email = payload.email.strip().lower()
            
            # Normalize priority (ensure it's a valid enum value)
            normalized_priority = payload.priority.value
            
            # Normalize ticket ID (uppercase, remove special characters except dashes)
            normalized_ticket_id = re.sub(r'[^A-Z0-9\-]', '', payload.ticket_id.upper())
            
            # Normalize dates to ISO format
            created_date = payload.created_at.isoformat()
            updated_date = payload.updated_at.isoformat()
            
            # Clean and normalize query text
            normalized_query = ' '.join(payload.query.split())  # Remove extra whitespace
            
            normalized_data = {
                "customer_name": normalized_name,
                "email": normalized_email,
                "priority": normalized_priority,
                "ticket_id": normalized_ticket_id,
                "created_date": created_date,
                "updated_date": updated_date,
                "query": normalized_query,
                "query_length": len(normalized_query),
                "normalization_applied": [
                    "name_title_case",
                    "email_lowercase", 
                    "ticket_id_cleanup",
                    "whitespace_normalized"
                ]
            }
            
            execution_time = (datetime.utcnow() - start_time).total_seconds() * 1000
            
            return {
                "success": True,
                "result": {"normalized": normalized_data},
                "execution_time_ms": execution_time,
                "server_type": "common",
                "ability": "normalize_fields"
            }
            
        except Exception as e:
            execution_time = (datetime.utcnow() - start_time).total_seconds() * 1000
            return {
                "success": False,
                "error": str(e),
                "execution_time_ms": execution_time,
                "server_type": "common",
                "ability": "normalize_fields"
            }
    
    async def _enrich_records(self, state: AgentState) -> Dict[str, Any]:
        """Enrich customer records with additional data (ATLAS server)"""
        
        start_time = datetime.utcnow()
        
        try:
            # Simulate external data lookups (in real implementation, this would query customer database)
            
            # Determine customer tier based on email domain and historical data
            customer_tier = "standard"
            email_domain = state.payload.email.split('@')[1] if '@' in state.payload.email else ""
            
            if email_domain in ["enterprise.com", "corp.com", "business.com"]:
                customer_tier = "enterprise"
            elif state.payload.priority in [TicketPriority.HIGH, TicketPriority.CRITICAL]:
                customer_tier = "premium"
            
            # Calculate SLA hours based on tier and priority
            sla_hours = 24  # default
            if customer_tier == "enterprise":
                sla_hours = 4 if state.payload.priority == TicketPriority.CRITICAL else 8
            elif customer_tier == "premium":
                sla_hours = 8 if state.payload.priority in [TicketPriority.HIGH, TicketPriority.CRITICAL] else 12
            
            # Simulate historical ticket lookup
            previous_tickets = 0
            if "repeat" in state.payload.query.lower() or "again" in state.payload.query.lower():
                previous_tickets = 2  # Indicates repeat customer
            
            # Calculate satisfaction score (simulated)
            satisfaction_score = 4.2  # default good score
            if state.payload.priority == TicketPriority.CRITICAL:
                satisfaction_score = 3.5  # Lower due to critical issue
            
            # Account status (simulated lookup)
            account_status = "active"
            if "cancel" in state.payload.query.lower() or "close" in state.payload.query.lower():
                account_status = "pending_cancellation"
            
            enriched_data = {
                "customer_tier": customer_tier,
                "sla_hours": sla_hours,
                "previous_tickets": previous_tickets,
                "satisfaction_score": satisfaction_score,
                "account_status": account_status,
                "email_domain": email_domain,
                "enrichment_timestamp": datetime.utcnow().isoformat(),
                "data_sources": ["customer_db", "ticket_history", "satisfaction_surveys"]
            }
            
            execution_time = (datetime.utcnow() - start_time).total_seconds() * 1000
            
            return {
                "success": True,
                "result": enriched_data,
                "execution_time_ms": execution_time,
                "server_type": "atlas",
                "ability": "enrich_records"
            }
            
        except Exception as e:
            execution_time = (datetime.utcnow() - start_time).total_seconds() * 1000
            return {
                "success": False,
                "error": str(e),
                "execution_time_ms": execution_time,
                "server_type": "atlas",
                "ability": "enrich_records"
            }
    
    async def _add_flags_calculations(self, state: AgentState) -> Dict[str, Any]:
        """Calculate priority flags and risk assessments (COMMON server)"""
        
        start_time = datetime.utcnow()
        
        try:
            # Get enriched data for calculations
            enriched_data = state.payload.enriched_records or {}
            sla_hours = enriched_data.get("sla_hours", 24)
            customer_tier = enriched_data.get("customer_tier", "standard")
            previous_tickets = enriched_data.get("previous_tickets", 0)
            
            # Calculate SLA risk
            hours_since_creation = (datetime.utcnow() - state.payload.created_at).total_seconds() / 3600
            sla_risk = "low"
            if hours_since_creation > (sla_hours * 0.8):
                sla_risk = "high"
            elif hours_since_creation > (sla_hours * 0.5):
                sla_risk = "medium"
            
            # Calculate complexity score (1-10)
            complexity_score = 3  # default
            
            # Increase complexity based on query content
            if any(word in state.payload.query.lower() for word in ["error", "broken", "not working", "crash"]):
                complexity_score += 2
            if any(word in state.payload.query.lower() for word in ["billing", "refund", "charge"]):
                complexity_score += 1
            if len(state.payload.query) > 200:
                complexity_score += 1
            if previous_tickets > 1:
                complexity_score += 1
                
            # Cap at 10
            complexity_score = min(complexity_score, 10)
            
            # Determine if auto-resolvable
            auto_resolvable = False
            simple_queries = ["password", "reset", "login", "how to"]
            if any(simple in state.payload.query.lower() for simple in simple_queries):
                auto_resolvable = True
            if complexity_score <= 3 and state.payload.priority in [TicketPriority.LOW, TicketPriority.MEDIUM]:
                auto_resolvable = True
            
            # Priority boost flag
            priority_boost = False
            if customer_tier == "enterprise" and state.payload.priority == TicketPriority.CRITICAL:
                priority_boost = True
            if previous_tickets > 2:  # Frustrated repeat customer
                priority_boost = True
            
            # Calculate estimated resolution time (minutes)
            estimated_resolution_time = 60  # default 1 hour
            if auto_resolvable:
                estimated_resolution_time = 15
            elif complexity_score >= 7:
                estimated_resolution_time = 240  # 4 hours
            elif customer_tier == "enterprise":
                estimated_resolution_time = 30
                
            # Customer effort score (1-5, lower is better)
            customer_effort_score = 2
            if complexity_score >= 7:
                customer_effort_score = 4
            elif auto_resolvable:
                customer_effort_score = 1
            
            flags_data = {
                "flags": {
                    "sla_risk": sla_risk,
                    "complexity_score": complexity_score,
                    "auto_resolvable": auto_resolvable,
                    "priority_boost": priority_boost
                },
                "calculations": {
                    "estimated_resolution_time": estimated_resolution_time,
                    "customer_effort_score": customer_effort_score,
                    "hours_since_creation": round(hours_since_creation, 2),
                    "sla_deadline": (state.payload.created_at + timedelta(hours=sla_hours)).isoformat()
                }
            }
            
            execution_time = (datetime.utcnow() - start_time).total_seconds() * 1000
            
            return {
                "success": True,
                "result": flags_data,
                "execution_time_ms": execution_time,
                "server_type": "common",
                "ability": "add_flags_calculations"
            }
            
        except Exception as e:
            execution_time = (datetime.utcnow() - start_time).total_seconds() * 1000
            return {
                "success": False,
                "error": str(e),
                "execution_time_ms": execution_time,
                "server_type": "common",
                "ability": "add_flags_calculations"
            }
