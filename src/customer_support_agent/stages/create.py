"""
CREATE Stage - Generate personalized customer responses (Deterministic)
"""

import asyncio
from datetime import datetime
from typing import Dict, Any

from ..core.stages import StageBase
from ..models.state import AgentState, StageResult, StageStatus
from ..utils.llm_client import llm_client


class CreateStage(StageBase):
    """Stage 9: CREATE - Generate personalized customer responses (Deterministic)"""
    
    async def execute(self, state: AgentState) -> StageResult:
        """Execute the CREATE stage logic"""
        
        stage_result = StageResult(
            stage_name="CREATE",
            status=StageStatus.RUNNING,
            started_at=datetime.utcnow()
        )
        
        try:
            # Execute response_generation ability
            response_result = await self._generate_response(state)
            
            abilities_executed = []
            mcp_calls = []
            
            if response_result["success"]:
                abilities_executed.append("response_generation")
                state.payload.generated_response = response_result["result"]
                
                mcp_calls.append({
                    "ability": "response_generation",
                    "server_type": "common",
                    "success": True,
                    "execution_time_ms": response_result.get("execution_time_ms", 0)
                })
                
                response_text = response_result["result"]
                word_count = len(response_text.split()) if isinstance(response_text, str) else 0
                state.payload.add_stage_note(
                    "CREATE", 
                    f"Generated personalized response ({word_count} words)"
                )
                
                stage_result.status = StageStatus.COMPLETED
            else:
                mcp_calls.append({
                    "ability": "response_generation",
                    "server_type": "common",
                    "success": False,
                    "error": response_result.get("error", "Response generation failed")
                })
                
                stage_result.status = StageStatus.FAILED
                stage_result.error_message = response_result.get("error", "Failed to generate customer response")
                state.record_error(stage_result.error_message)
            
            # Update stage result
            stage_result.abilities_executed = abilities_executed
            stage_result.mcp_calls = mcp_calls
                
        except Exception as e:
            stage_result.status = StageStatus.FAILED
            stage_result.error_message = str(e)
            state.record_error(f"CREATE stage exception: {str(e)}")
        
        finally:
            stage_result.completed_at = datetime.utcnow()
            stage_result.execution_time_ms = int(
                (stage_result.completed_at - stage_result.started_at).total_seconds() * 1000
            )
        
        return stage_result
    
    async def _generate_response(self, state: AgentState) -> Dict[str, Any]:
        """Generate personalized customer response using enhanced prompts"""
        
        start_time = datetime.utcnow()
        
        try:
            # Use enhanced prompting for response generation
            try:
                from ..utils.prompt_manager import enhanced_prompt_manager
                prompts = enhanced_prompt_manager.get_prompt("create", state)
                
                response = await llm_client.generate_response(
                    prompts["user_prompt"],
                    prompts["system_prompt"],
                    max_tokens=600
                )
                
                if response.success:
                    try:
                        import json
                        response_data = json.loads(response.content)
                        
                        # Track prompt effectiveness
                        enhanced_prompt_manager.track_prompt_effectiveness(
                            "create",
                            True,
                            0.9  # High confidence for successful response generation
                        )
                        
                        # Extract the response text
                        response_text = response_data.get("response_text", response.content)
                        
                        execution_time = (datetime.utcnow() - start_time).total_seconds() * 1000
                        
                        return {
                            "success": True,
                            "result": response_text,
                            "execution_time_ms": execution_time,
                            "server_type": "common",
                            "ability": "response_generation",
                            "analysis": response_data.get("response_analysis", {})
                        }
                        
                    except json.JSONDecodeError:
                        # If not JSON, use the content directly
                        enhanced_prompt_manager.track_prompt_effectiveness("create", True, 0.8)
                        
                        execution_time = (datetime.utcnow() - start_time).total_seconds() * 1000
                        
                        return {
                            "success": True,
                            "result": response.content,
                            "execution_time_ms": execution_time,
                            "server_type": "common",
                            "ability": "response_generation"
                        }
                else:
                    enhanced_prompt_manager.track_prompt_effectiveness("create", False, 0.5)
                    
            except ImportError:
                pass
            
            # Fallback to using LLM client directly
            context = self._build_response_context(state)
            response_text = await llm_client.generate_customer_response(context, state)
            
            execution_time = (datetime.utcnow() - start_time).total_seconds() * 1000
            
            return {
                "success": True,
                "result": response_text,
                "execution_time_ms": execution_time,
                "server_type": "common",
                "ability": "response_generation"
            }
            
        except Exception as e:
            execution_time = (datetime.utcnow() - start_time).total_seconds() * 1000
            return {
                "success": False,
                "error": str(e),
                "execution_time_ms": execution_time,
                "server_type": "common",
                "ability": "response_generation"
            }
    
    def _build_response_context(self, state: AgentState) -> Dict[str, Any]:
        """Build context for response generation"""
        
        # Extract key information from the state
        parsed_data = state.payload.parsed_request or {}
        entities = state.payload.extracted_entities or {"entities": {}}
        solution_scores = state.payload.solution_scores or {}
        
        # Get customer information
        enriched_data = state.payload.enriched_records or {}
        
        # Determine issue type and resolution approach
        intent = parsed_data.get("structured_data", {}).get("intent", "general_inquiry")
        issue_type = entities.get("entities", {}).get("issue_type", "general")
        
        # Determine resolution actions taken
        resolution_actions = []
        
        if state.escalated:
            resolution_actions.append("escalated_to_specialist")
        elif solution_scores.get("auto_resolve"):
            resolution_actions.append("automated_resolution_applied")
        else:
            resolution_actions.append("manual_investigation_completed")
        
        # Check if ticket was updated
        if state.payload.ticket_updates:
            resolution_actions.append("ticket_status_updated")
        
        # Build comprehensive context
        context = {
            "customer_name": state.payload.customer_name,
            "customer_tier": enriched_data.get("customer_tier", "standard"),
            "issue_type": issue_type,
            "intent": intent,
            "priority": state.payload.priority.value,
            "resolution_actions": resolution_actions,
            "escalated": state.escalated,
            "requires_follow_up": state.requires_human_input,
            "sentiment": parsed_data.get("structured_data", {}).get("sentiment", "neutral"),
            "complexity_score": state.payload.flags_calculations.get("flags", {}).get("complexity_score", 3) if state.payload.flags_calculations else 3,
            "session_id": state.context.session_id,
            "ticket_id": state.payload.ticket_id
        }
        
        return context
    
    def _assess_response_quality(self, response_text: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Assess the quality of the generated response"""
        
        quality_metrics = {
            "length_appropriate": 50 <= len(response_text.split()) <= 200,
            "includes_customer_name": context["customer_name"].lower() in response_text.lower(),
            "addresses_issue_type": context["issue_type"] in response_text.lower(),
            "professional_tone": any(word in response_text.lower() for word in ["thank", "appreciate", "understand", "help"]),
            "actionable": any(word in response_text.lower() for word in ["will", "have", "resolved", "updated", "next"])
        }
        
        # Calculate overall quality score
        quality_score = sum(quality_metrics.values()) / len(quality_metrics)
        
        return {
            "quality_score": quality_score,
            "metrics": quality_metrics,
            "word_count": len(response_text.split()),
            "estimated_reading_time": len(response_text.split()) // 200  # words per minute
        }



