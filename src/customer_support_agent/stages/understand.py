"""
UNDERSTAND Stage - Parse request text and extract entities
"""

import asyncio
from datetime import datetime
from typing import Dict, Any

from ..core.stages import StageBase
from ..models.state import AgentState, StageResult, StageStatus
from ..utils.llm_client import llm_client


class UnderstandStage(StageBase):
    """Stage 2: UNDERSTAND - Parse request and extract entities (Deterministic)"""
    
    async def execute(self, state: AgentState) -> StageResult:
        """Execute the UNDERSTAND stage logic"""
        
        stage_result = StageResult(
            stage_name="UNDERSTAND",
            status=StageStatus.RUNNING,
            started_at=datetime.utcnow()
        )
        
        try:
            # Execute both abilities in sequence (deterministic)
            parse_result = await self._parse_request_text(state)
            entities_result = await self._extract_entities(state)
            
            abilities_executed = []
            mcp_calls = []
            
            # Process parse_request_text result
            if parse_result["success"]:
                abilities_executed.append("parse_request_text")
                state.payload.parsed_request = parse_result["result"]
                
                mcp_calls.append({
                    "ability": "parse_request_text",
                    "server_type": "common",
                    "success": True,
                    "execution_time_ms": parse_result.get("execution_time_ms", 0)
                })
                
                state.payload.add_stage_note(
                    "UNDERSTAND", 
                    f"Request parsed with intent: {parse_result['result']['structured_data'].get('intent', 'unknown')}"
                )
            else:
                mcp_calls.append({
                    "ability": "parse_request_text",
                    "server_type": "common",
                    "success": False,
                    "error": parse_result.get("error", "Parse failed")
                })
                state.payload.add_stage_note("UNDERSTAND", f"Parse request failed: {parse_result.get('error')}")
            
            # Process extract_entities result
            if entities_result["success"]:
                abilities_executed.append("extract_entities")
                state.payload.extracted_entities = entities_result["result"]
                
                mcp_calls.append({
                    "ability": "extract_entities",
                    "server_type": "atlas",
                    "success": True,
                    "execution_time_ms": entities_result.get("execution_time_ms", 0)
                })
                
                entities = entities_result["result"]["entities"]
                issue_type = entities.get("issue_type", "general")
                state.payload.add_stage_note(
                    "UNDERSTAND", 
                    f"Entities extracted - Issue type: {issue_type}"
                )
            else:
                mcp_calls.append({
                    "ability": "extract_entities",
                    "server_type": "atlas",
                    "success": False,
                    "error": entities_result.get("error", "Entity extraction failed")
                })
                state.payload.add_stage_note("UNDERSTAND", f"Entity extraction failed: {entities_result.get('error')}")
            
            # Update stage result
            stage_result.abilities_executed = abilities_executed
            stage_result.mcp_calls = mcp_calls
            
            # Mark as completed if at least one ability succeeded
            if abilities_executed:
                stage_result.status = StageStatus.COMPLETED
            else:
                stage_result.status = StageStatus.FAILED
                stage_result.error_message = "Both parsing and entity extraction failed"
                state.record_error("UNDERSTAND stage: All abilities failed")
                
        except Exception as e:
            stage_result.status = StageStatus.FAILED
            stage_result.error_message = str(e)
            state.record_error(f"UNDERSTAND stage exception: {str(e)}")
        
        finally:
            stage_result.completed_at = datetime.utcnow()
            stage_result.execution_time_ms = int(
                (stage_result.completed_at - stage_result.started_at).total_seconds() * 1000
            )
        
        return stage_result
    
    async def _parse_request_text(self, state: AgentState) -> Dict[str, Any]:
        """Parse customer request text using LLM (COMMON server)"""
        
        start_time = datetime.utcnow()
        
        try:
            # Use enhanced LLM prompts to parse the customer request
            parsed_data = await llm_client.parse_customer_request(
                query=state.payload.query,
                customer_name=state.payload.customer_name,
                state=state
            )
            
            execution_time = (datetime.utcnow() - start_time).total_seconds() * 1000
            
            return {
                "success": True,
                "result": parsed_data,
                "execution_time_ms": execution_time,
                "server_type": "common",
                "ability": "parse_request_text"
            }
            
        except Exception as e:
            execution_time = (datetime.utcnow() - start_time).total_seconds() * 1000
            return {
                "success": False,
                "error": str(e),
                "execution_time_ms": execution_time,
                "server_type": "common",
                "ability": "parse_request_text"
            }
    
    async def _extract_entities(self, state: AgentState) -> Dict[str, Any]:
        """Extract entities from customer request using LLM (ATLAS server)"""
        
        start_time = datetime.utcnow()
        
        try:
            # Use enhanced LLM prompts to extract entities
            entities_data = await llm_client.extract_entities(state.payload.query, state)
            
            execution_time = (datetime.utcnow() - start_time).total_seconds() * 1000
            
            return {
                "success": True,
                "result": entities_data,
                "execution_time_ms": execution_time,
                "server_type": "atlas",
                "ability": "extract_entities"
            }
            
        except Exception as e:
            execution_time = (datetime.utcnow() - start_time).total_seconds() * 1000
            return {
                "success": False,
                "error": str(e),
                "execution_time_ms": execution_time,
                "server_type": "atlas",
                "ability": "extract_entities"
            }
