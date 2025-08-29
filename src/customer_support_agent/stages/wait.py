"""
WAIT Stage - Extract and store customer answers (Deterministic)
"""

import asyncio
from datetime import datetime
from typing import Dict, Any

from ..core.stages import StageBase
from ..models.state import AgentState, StageResult, StageStatus
from ..utils.llm_client import llm_client


class WaitStage(StageBase):
    """Stage 5: WAIT - Extract and store customer answer (Deterministic)"""
    
    async def execute(self, state: AgentState) -> StageResult:
        """Execute the WAIT stage logic"""
        
        stage_result = StageResult(
            stage_name="WAIT",
            status=StageStatus.RUNNING,
            started_at=datetime.utcnow()
        )
        
        try:
            # Execute both abilities in sequence (deterministic)
            extract_result = await self._extract_answer(state)
            store_result = await self._store_answer(state)
            
            abilities_executed = []
            mcp_calls = []
            
            # Process extract_answer result
            if extract_result["success"]:
                abilities_executed.append("extract_answer")
                # The answer extraction updates customer_answers directly
                
                mcp_calls.append({
                    "ability": "extract_answer",
                    "server_type": "atlas",
                    "success": True,
                    "execution_time_ms": extract_result.get("execution_time_ms", 0)
                })
                
                state.payload.add_stage_note("WAIT", "Customer answer extracted successfully")
            else:
                mcp_calls.append({
                    "ability": "extract_answer",
                    "server_type": "atlas",
                    "success": False,
                    "error": extract_result.get("error", "Answer extraction failed")
                })
            
            # Process store_answer result  
            if store_result["success"]:
                abilities_executed.append("store_answer")
                
                mcp_calls.append({
                    "ability": "store_answer",
                    "server_type": "state",
                    "success": True,
                    "execution_time_ms": store_result.get("execution_time_ms", 0)
                })
                
                state.payload.add_stage_note("WAIT", "Customer answer stored in state")
            else:
                mcp_calls.append({
                    "ability": "store_answer",
                    "server_type": "state",
                    "success": False,
                    "error": store_result.get("error", "Answer storage failed")
                })
            
            # Update stage result
            stage_result.abilities_executed = abilities_executed
            stage_result.mcp_calls = mcp_calls
            
            # Mark as completed if at least extract succeeded
            if "extract_answer" in abilities_executed:
                stage_result.status = StageStatus.COMPLETED
                # Clear human input requirement since we got the answer
                state.requires_human_input = False
            else:
                stage_result.status = StageStatus.FAILED
                stage_result.error_message = "Failed to extract customer answer"
                state.record_error("WAIT stage: Answer extraction failed")
                
        except Exception as e:
            stage_result.status = StageStatus.FAILED
            stage_result.error_message = str(e)
            state.record_error(f"WAIT stage exception: {str(e)}")
        
        finally:
            stage_result.completed_at = datetime.utcnow()
            stage_result.execution_time_ms = int(
                (stage_result.completed_at - stage_result.started_at).total_seconds() * 1000
            )
        
        return stage_result
    
    async def _extract_answer(self, state: AgentState) -> Dict[str, Any]:
        """Extract structured answer from customer response (ATLAS server)"""
        
        start_time = datetime.utcnow()
        
        try:
            # In a real implementation, this would wait for actual customer response
            # For demo purposes, we'll simulate receiving and processing an answer
            
            # Get the clarification questions that were asked
            questions = state.payload.clarification_questions or []
            
            # Simulate customer response based on the type of questions asked
            simulated_response = await self._simulate_customer_response(state, questions)
            
            # Extract structured information from the response
            if simulated_response:
                # Use LLM to parse the customer's answer if available
                structured_answer = await self._parse_customer_answer(simulated_response, questions)
                
                # Store the structured answer
                state.payload.customer_answers = structured_answer
                
                execution_time = (datetime.utcnow() - start_time).total_seconds() * 1000
                
                return {
                    "success": True,
                    "result": structured_answer,
                    "execution_time_ms": execution_time,
                    "server_type": "atlas",
                    "ability": "extract_answer"
                }
            else:
                # No response received (timeout scenario)
                execution_time = (datetime.utcnow() - start_time).total_seconds() * 1000
                return {
                    "success": False,
                    "error": "No customer response received",
                    "execution_time_ms": execution_time,
                    "server_type": "atlas",
                    "ability": "extract_answer"
                }
                
        except Exception as e:
            execution_time = (datetime.utcnow() - start_time).total_seconds() * 1000
            return {
                "success": False,
                "error": str(e),
                "execution_time_ms": execution_time,
                "server_type": "atlas",
                "ability": "extract_answer"
            }
    
    async def _store_answer(self, state: AgentState) -> Dict[str, Any]:
        """Store the extracted answer in state management (STATE server)"""
        
        start_time = datetime.utcnow()
        
        try:
            # Validate that we have customer answers to store
            if not state.payload.customer_answers:
                execution_time = (datetime.utcnow() - start_time).total_seconds() * 1000
                return {
                    "success": False,
                    "error": "No customer answers to store",
                    "execution_time_ms": execution_time,
                    "server_type": "state",
                    "ability": "store_answer"
                }
            
            # Update payload metadata
            state.payload.updated_at = datetime.utcnow()
            
            # Add to audit trail
            audit_entry = {
                "timestamp": datetime.utcnow().isoformat(),
                "stage": "WAIT",
                "action": "answer_stored",
                "answer_count": len(state.payload.customer_answers) if isinstance(state.payload.customer_answers, dict) else 1
            }
            
            if not hasattr(state.payload, 'audit_trail'):
                state.payload.audit_trail = []
            state.payload.audit_trail.append(audit_entry)
            
            execution_time = (datetime.utcnow() - start_time).total_seconds() * 1000
            
            return {
                "success": True,
                "result": {"stored": True, "answer_count": len(state.payload.customer_answers) if isinstance(state.payload.customer_answers, dict) else 1},
                "execution_time_ms": execution_time,
                "server_type": "state",
                "ability": "store_answer"
            }
            
        except Exception as e:
            execution_time = (datetime.utcnow() - start_time).total_seconds() * 1000
            return {
                "success": False,
                "error": str(e),
                "execution_time_ms": execution_time,
                "server_type": "state",
                "ability": "store_answer"
            }
    
    async def _simulate_customer_response(self, state: AgentState, questions: list) -> str:
        """Simulate customer response for demo purposes"""
        
        # In real implementation, this would wait for actual customer input
        # For demo, we generate realistic responses based on the original query
        
        original_query = state.payload.query.lower()
        
        responses = []
        
        for question in questions:
            if "order number" in question.lower():
                responses.append("My order number is ORD-78910")
            elif "error message" in question.lower():
                if "api" in original_query:
                    responses.append("I'm getting 'API_500_TIMEOUT' error")
                else:
                    responses.append("The error says 'Connection failed'")
            elif "when" in question.lower() and "notice" in question.lower():
                responses.append("I first noticed this issue yesterday around 3 PM")
            elif "steps" in question.lower():
                responses.append("I was trying to process an order when it happened")
            elif "details" in question.lower():
                responses.append("It happens every time I try to access my account")
            elif "password" in question.lower():
                responses.append("I tried the reset link but it didn't work")
            elif "account" in question.lower():
                responses.append("My username is mike.davis@example.com")
            elif "billing" in question.lower():
                responses.append("I was charged $2,500 instead of $250")
            elif "provide" in question.lower():
                responses.append("Here's the information you requested")
            else:
                responses.append("Yes, that's correct. I can provide more details if needed")
        
        # Ensure we always have at least one response
        if not responses:
            responses = ["I understand your question. Let me provide the details you need."]
        
        return ". ".join(responses)
    
    async def _parse_customer_answer(self, response: str, questions: list) -> Dict[str, str]:
        """Parse customer response into structured format"""
        
        # Try LLM parsing first if available
        if hasattr(llm_client, 'client') and llm_client.client:
            try:
                system_prompt = """Parse customer responses to support questions into structured data.
                
                Extract specific information mentioned in the response:
                - order_number: Any order/transaction IDs
                - error_message: Specific error messages or codes
                - timeframe: When the issue occurred
                - steps_taken: What the customer was doing
                - additional_details: Any other relevant information
                
                Return as JSON object."""
                
                user_prompt = f"""Customer answered these questions: {questions}
                
                Their response: "{response}"
                
                Please extract structured information from this response."""
                
                llm_response = await llm_client.generate_response(user_prompt, system_prompt, max_tokens=300)
                
                if llm_response.success:
                    import json
                    try:
                        return json.loads(llm_response.content)
                    except json.JSONDecodeError:
                        pass
            except Exception:
                pass
        
        # Fallback: Rule-based parsing
        structured = {}
        response_lower = response.lower()
        
        # Extract order numbers
        import re
        order_match = re.search(r'(ord|order)[^\w]*([a-z0-9\-]+)', response_lower)
        if order_match:
            structured["order_number"] = order_match.group(2).upper()
        
        # Extract error messages
        error_match = re.search(r'(error|code)[^\w]*([a-z0-9_\-]+)', response_lower)
        if error_match:
            structured["error_message"] = error_match.group(2).upper()
        
        # Extract timeframes
        if any(word in response_lower for word in ["yesterday", "today", "ago", "pm", "am"]):
            time_match = re.search(r'(yesterday|today|\d+\s*(hours?|days?)\s*ago|\d+\s*(pm|am))', response_lower)
            if time_match:
                structured["timeframe"] = time_match.group(0)
        
        # Store full response as well
        structured["full_response"] = response
        
        return structured
