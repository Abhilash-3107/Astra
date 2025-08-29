"""
ASK Stage - Request clarification from customer (Human Interaction)
"""

import asyncio
from datetime import datetime
from typing import Dict, Any, List

from ..core.stages import StageBase
from ..models.state import AgentState, StageResult, StageStatus
from ..utils.llm_client import llm_client


class AskStage(StageBase):
    """Stage 4: ASK - Request clarification from customer (Human Interaction)"""
    
    async def execute(self, state: AgentState) -> StageResult:
        """Execute the ASK stage logic"""
        
        stage_result = StageResult(
            stage_name="ASK",
            status=StageStatus.RUNNING,
            started_at=datetime.utcnow()
        )
        
        try:
            # Execute clarify_question ability
            clarify_result = await self._clarify_question(state)
            
            abilities_executed = []
            mcp_calls = []
            
            if clarify_result["success"]:
                abilities_executed.append("clarify_question")
                state.payload.clarification_questions = clarify_result["result"]
                
                mcp_calls.append({
                    "ability": "clarify_question",
                    "server_type": "atlas",
                    "success": True,
                    "execution_time_ms": clarify_result.get("execution_time_ms", 0)
                })
                
                questions = clarify_result["result"]
                if questions:
                    state.payload.add_stage_note(
                        "ASK", 
                        f"Generated {len(questions)} clarification questions"
                    )
                    
                    # Mark that human input is required
                    state.requires_human_input = True
                else:
                    state.payload.add_stage_note("ASK", "No clarification needed - proceeding")
                
                stage_result.status = StageStatus.COMPLETED
            else:
                mcp_calls.append({
                    "ability": "clarify_question", 
                    "server_type": "atlas",
                    "success": False,
                    "error": clarify_result.get("error", "Question generation failed")
                })
                
                stage_result.status = StageStatus.FAILED
                stage_result.error_message = clarify_result.get("error", "Failed to generate clarification questions")
                state.record_error(stage_result.error_message)
            
            # Update stage result
            stage_result.abilities_executed = abilities_executed
            stage_result.mcp_calls = mcp_calls
                
        except Exception as e:
            stage_result.status = StageStatus.FAILED
            stage_result.error_message = str(e)
            state.record_error(f"ASK stage exception: {str(e)}")
        
        finally:
            stage_result.completed_at = datetime.utcnow()
            stage_result.execution_time_ms = int(
                (stage_result.completed_at - stage_result.started_at).total_seconds() * 1000
            )
        
        return stage_result
    
    async def _clarify_question(self, state: AgentState) -> Dict[str, Any]:
        """Generate clarification questions for the customer (ATLAS server)"""
        
        start_time = datetime.utcnow()
        
        try:
            # Analyze what information is missing based on the parsed request and entities
            parsed_data = state.payload.parsed_request or {}
            entities = state.payload.extracted_entities or {"entities": {}}
            flags = state.payload.flags_calculations or {"flags": {}}
            
            # Determine if clarification is needed
            clarification_needed = await self._assess_clarification_needed(state)
            
            if not clarification_needed:
                # No clarification needed
                execution_time = (datetime.utcnow() - start_time).total_seconds() * 1000
                return {
                    "success": True,
                    "result": [],
                    "execution_time_ms": execution_time,
                    "server_type": "atlas",
                    "ability": "clarify_question"
                }
            
            # Generate intelligent clarification questions using enhanced prompts
            questions = await self._generate_clarification_questions(state)
            
            execution_time = (datetime.utcnow() - start_time).total_seconds() * 1000
            
            return {
                "success": True,
                "result": questions,
                "execution_time_ms": execution_time,
                "server_type": "atlas", 
                "ability": "clarify_question"
            }
            
        except Exception as e:
            execution_time = (datetime.utcnow() - start_time).total_seconds() * 1000
            return {
                "success": False,
                "error": str(e),
                "execution_time_ms": execution_time,
                "server_type": "atlas",
                "ability": "clarify_question"
            }
    
    async def _assess_clarification_needed(self, state: AgentState) -> bool:
        """Assess whether clarification questions are needed"""
        
        # Get analysis data
        parsed_data = state.payload.parsed_request or {}
        entities = state.payload.extracted_entities or {"entities": {}}
        flags = state.payload.flags_calculations or {"flags": {}}
        
        confidence = parsed_data.get("confidence", 0.5)
        entity_confidence = entities.get("confidence", 0.5)
        complexity_score = flags.get("flags", {}).get("complexity_score", 3)
        
        # Clarification needed if:
        # 1. Low confidence in parsing or entities
        # 2. High complexity issue
        # 3. Missing critical information
        # 4. Ambiguous request
        
        if confidence < 0.7 or entity_confidence < 0.7:
            return True
            
        if complexity_score >= 7:
            return True
            
        # Check for missing critical information
        entity_data = entities.get("entities", {})
        
        # For billing issues, we need order numbers or amounts
        if "billing" in state.payload.query.lower():
            if not entity_data.get("order_number") and not entity_data.get("amounts"):
                return True
        
        # For technical issues, we need specific error details
        if any(word in state.payload.query.lower() for word in ["error", "broken", "not working"]):
            if len(state.payload.query) < 50:  # Very brief description
                return True
        
        # Check for ambiguous language
        ambiguous_phrases = ["something", "it", "this thing", "doesn't work"]
        if any(phrase in state.payload.query.lower() for phrase in ambiguous_phrases):
            return True
        
        return False
    
    async def _generate_clarification_questions(self, state: AgentState) -> List[str]:
        """Generate intelligent clarification questions using enhanced prompts"""
        
        try:
            # Use enhanced prompting for question generation
            from ..utils.prompt_manager import enhanced_prompt_manager
            prompts = enhanced_prompt_manager.get_prompt("ask", state)
            
            response = await llm_client.generate_response(
                prompts["user_prompt"],
                prompts["system_prompt"],
                max_tokens=600
            )
            
            if response.success:
                import json
                try:
                    question_data = json.loads(response.content)
                    
                    # Track prompt effectiveness
                    enhanced_prompt_manager.track_prompt_effectiveness(
                        "ask",
                        True,
                        0.9  # High confidence for successful question generation
                    )
                    
                    # Extract questions from the structured response
                    optimized_questions = question_data.get("optimized_questions", [])
                    return [q.get("question", "") for q in optimized_questions if q.get("question")]
                    
                except json.JSONDecodeError:
                    enhanced_prompt_manager.track_prompt_effectiveness("ask", False, 0.5)
                    pass
        except ImportError:
            pass
        
        # Fallback to original LLM approach
        customer_query = state.payload.query
        customer_name = state.payload.customer_name
        parsed_data = state.payload.parsed_request or {}
        entities = state.payload.extracted_entities or {"entities": {}}
        
        intent = parsed_data.get("structured_data", {}).get("intent", "general")
        issue_type = entities.get("entities", {}).get("issue_type", "general")
        
        # Build context string
        context = f"""
        Customer: {customer_name}
        Original Query: "{customer_query}"
        Detected Intent: {intent}
        Issue Type: {issue_type}
        """
        
        # Use LLM to generate questions if available
        if hasattr(llm_client, 'client') and llm_client.client:
            try:
                system_prompt = """You are a customer support agent. Generate 1-3 specific clarifying questions to better understand the customer's issue.

                Guidelines:
                - Ask only essential questions needed to resolve the issue
                - Be specific and avoid generic questions
                - Focus on missing technical details, timeline, or context
                - Keep questions conversational and helpful
                - Return as a JSON array of strings

                Example: ["Can you provide your order number?", "When did you first notice this issue?"]
                """
                
                user_prompt = f"""Based on this customer request, what clarifying questions should I ask?

                {context}

                Generate specific questions that would help resolve this issue efficiently."""
                
                response = await llm_client.generate_response(user_prompt, system_prompt, max_tokens=300)
                
                if response.success:
                    try:
                        import json
                        questions = json.loads(response.content)
                        if isinstance(questions, list) and all(isinstance(q, str) for q in questions):
                            return questions[:3]  # Limit to 3 questions
                    except json.JSONDecodeError:
                        pass
            except Exception:
                pass
        
        # Fallback: Generate rule-based questions
        questions = []
        
        # Billing-specific questions
        if "billing" in customer_query.lower() or "charge" in customer_query.lower():
            if not entities.get("entities", {}).get("order_number"):
                questions.append("Can you provide your order number or transaction ID?")
            if "refund" in customer_query.lower():
                questions.append("What is the reason for requesting this refund?")
        
        # Technical issue questions
        elif any(word in customer_query.lower() for word in ["error", "broken", "not working"]):
            questions.append("What specific error message are you seeing?")
            questions.append("When did you first notice this issue?")
            if "login" not in customer_query.lower():
                questions.append("What steps were you taking when the issue occurred?")
        
        # Account-related questions
        elif "account" in customer_query.lower():
            questions.append("Can you confirm the email address associated with your account?")
        
        # Generic clarification for ambiguous requests
        else:
            if len(customer_query) < 50:
                questions.append("Can you provide more details about what you're experiencing?")
            if any(word in customer_query.lower() for word in ["help", "assistance"]):
                questions.append("What specific area would you like help with?")
        
        # Limit to 3 questions maximum
        return questions[:3]
