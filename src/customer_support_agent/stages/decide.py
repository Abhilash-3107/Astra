"""
DECIDE Stage - Sophisticated Non-Deterministic Decision Making
"""

import asyncio
from datetime import datetime
from typing import Dict, Any, List, Tuple
import random

from ..core.stages import StageBase
from ..models.state import AgentState, StageResult, StageStatus
from ..utils.llm_client import llm_client


class DecideStage(StageBase):
    """Stage 7: DECIDE - Advanced Non-Deterministic Decision Making"""
    
    async def execute(self, state: AgentState) -> StageResult:
        """Execute sophisticated non-deterministic decision logic"""
        
        stage_result = StageResult(
            stage_name="DECIDE",
            status=StageStatus.RUNNING,
            started_at=datetime.utcnow()
        )
        
        try:
            # Phase 1: Analyze context and determine decision strategy
            decision_context = await self._analyze_decision_context(state)
            
            # Phase 2: Dynamic ability selection using intelligent algorithms  
            selected_abilities = await self._select_abilities_dynamically(decision_context)
            
            # Phase 3: Execute selected abilities with adaptive orchestration
            execution_results = await self._execute_selected_abilities(state, selected_abilities)
            
            # Phase 4: Evaluate outcomes and make final decisions
            final_decisions = await self._evaluate_and_decide(state, execution_results, decision_context)
            
            # Update stage result
            stage_result.abilities_executed = [ability["name"] for ability in selected_abilities]
            stage_result.mcp_calls = execution_results.get("mcp_calls", [])
            stage_result.output_data = {
                "decision_context": decision_context,
                "selected_abilities": selected_abilities,
                "final_decisions": final_decisions
            }
            
            # Apply decisions to state
            await self._apply_decisions_to_state(state, final_decisions)
            
            stage_result.status = StageStatus.COMPLETED
            state.payload.add_stage_note("DECIDE", f"Made {len(final_decisions)} strategic decisions using {len(selected_abilities)} abilities")
            
        except Exception as e:
            stage_result.status = StageStatus.FAILED
            stage_result.error_message = str(e)
            state.record_error(f"DECIDE stage exception: {str(e)}")
        
        finally:
            stage_result.completed_at = datetime.utcnow()
            stage_result.execution_time_ms = int(
                (stage_result.completed_at - stage_result.started_at).total_seconds() * 1000
            )
        
        return stage_result
    
    async def _analyze_decision_context(self, state: AgentState) -> Dict[str, Any]:
        """Analyze complete context to determine decision strategy"""
        
        # Gather all available intelligence
        parsed_data = state.payload.parsed_request or {}
        entities = state.payload.extracted_entities or {"entities": {}}
        enriched_data = state.payload.enriched_records or {}
        flags = state.payload.flags_calculations or {"flags": {}, "calculations": {}}
        kb_results = state.payload.knowledge_base_results or []
        customer_answers = state.payload.customer_answers or {}
        
        # Calculate decision factors
        context = {
            # Customer profile factors
            "customer_tier": enriched_data.get("customer_tier", "standard"),
            "satisfaction_score": enriched_data.get("satisfaction_score", 4.0),
            "previous_tickets": enriched_data.get("previous_tickets", 0),
            "account_status": enriched_data.get("account_status", "active"),
            
            # Issue analysis factors
            "intent": parsed_data.get("structured_data", {}).get("intent", "general"),
            "sentiment": parsed_data.get("structured_data", {}).get("sentiment", "neutral"),
            "urgency": parsed_data.get("structured_data", {}).get("urgency", "medium"),
            "issue_type": entities.get("entities", {}).get("issue_type", "general"),
            "complexity_score": flags.get("flags", {}).get("complexity_score", 3),
            
            # Resolution factors
            "auto_resolvable": flags.get("flags", {}).get("auto_resolvable", False),
            "sla_risk": flags.get("flags", {}).get("sla_risk", "low"),
            "estimated_time": flags.get("calculations", {}).get("estimated_resolution_time", 60),
            "kb_results_count": len(kb_results),
            "kb_high_relevance": len([r for r in kb_results if r.get("relevance_score", 0) > 0.8]),
            
            # Context enrichment
            "has_error_details": bool(customer_answers.get("error_message")),
            "has_order_info": bool(customer_answers.get("order_number")),
            "priority": state.payload.priority.value,
            "escalation_indicators": await self._calculate_escalation_indicators(state)
        }
        
        # Determine decision strategy
        context["decision_strategy"] = await self._determine_decision_strategy(context)
        
        return context
    
    async def _determine_decision_strategy(self, context: Dict[str, Any]) -> str:
        """Determine the best decision strategy based on context"""
        
        # Strategy 1: Auto-Resolution (simple, high-confidence cases)
        if (context["auto_resolvable"] and 
            context["kb_high_relevance"] > 0 and 
            context["complexity_score"] <= 3):
            return "auto_resolve"
        
        # Strategy 2: Escalation (complex, high-priority, or enterprise)
        if (context["customer_tier"] == "enterprise" and context["priority"] == "critical") or \
           (context["complexity_score"] >= 8) or \
           (context["sla_risk"] == "high") or \
           (context["escalation_indicators"] >= 3):
            return "escalate"
        
        # Strategy 3: Assisted Resolution (moderate complexity)
        if (context["kb_results_count"] > 0 and 
            context["complexity_score"] >= 4 and 
            context["complexity_score"] <= 6):
            return "assisted_resolve"
        
        # Strategy 4: Investigation (insufficient information)
        if (context["kb_results_count"] == 0 or 
            not context["has_error_details"] and context["issue_type"] == "technical"):
            return "investigate"
        
        # Default: Standard Resolution
        return "standard_resolve"
    
    async def _select_abilities_dynamically(self, context: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Dynamically select abilities based on decision strategy and context"""
        
        strategy = context["decision_strategy"]
        available_abilities = [
            {
                "name": "solution_evaluation",
                "server_type": "common",
                "priority": 1,
                "conditions": ["always"],
                "execution_time": 45
            },
            {
                "name": "escalation_decision", 
                "server_type": "atlas",
                "priority": 2,
                "conditions": ["escalate", "high_complexity", "enterprise"],
                "execution_time": 30
            },
            {
                "name": "update_payload",
                "server_type": "state",
                "priority": 3,
                "conditions": ["always"],
                "execution_time": 10
            },
            {
                "name": "risk_assessment",
                "server_type": "common", 
                "priority": 2,
                "conditions": ["escalate", "investigate"],
                "execution_time": 25
            },
            {
                "name": "confidence_scoring",
                "server_type": "common",
                "priority": 2,
                "conditions": ["auto_resolve", "assisted_resolve"],
                "execution_time": 20
            }
        ]
        
        # Score and rank abilities based on context
        scored_abilities = []
        for ability in available_abilities:
            score = await self._score_ability_relevance(ability, context)
            if score > 0:
                ability_with_score = ability.copy()
                ability_with_score["relevance_score"] = score
                scored_abilities.append(ability_with_score)
        
        # Sort by score and priority
        scored_abilities.sort(key=lambda x: (x["relevance_score"], -x["priority"]), reverse=True)
        
        # Select abilities based on strategy
        selected = await self._apply_selection_strategy(scored_abilities, strategy, context)
        
        return selected
    
    async def _score_ability_relevance(self, ability: Dict[str, Any], context: Dict[str, Any]) -> float:
        """Score how relevant an ability is for the current context"""
        
        score = 0.0
        strategy = context["decision_strategy"]
        
        # Base score from conditions
        if "always" in ability["conditions"]:
            score += 0.5
        
        if strategy in ability["conditions"]:
            score += 0.4
        
        # Strategy-specific scoring
        if strategy == "escalate" and ability["name"] == "escalation_decision":
            score += 0.3
        elif strategy == "auto_resolve" and ability["name"] == "confidence_scoring":
            score += 0.3
        elif strategy == "investigate" and ability["name"] == "risk_assessment":
            score += 0.3
        
        # Context-based adjustments
        if context["customer_tier"] == "enterprise":
            if ability["name"] == "escalation_decision":
                score += 0.2
        
        if context["complexity_score"] >= 7:
            if ability["name"] == "risk_assessment":
                score += 0.2
        
        if context["sla_risk"] == "high":
            if ability["name"] == "escalation_decision":
                score += 0.25
        
        return min(score, 1.0)
    
    async def _apply_selection_strategy(self, scored_abilities: List[Dict[str, Any]], strategy: str, context: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Apply strategy-specific ability selection logic"""
        
        selected = []
        
        if strategy == "auto_resolve":
            # Fast, confident resolution
            selected = [a for a in scored_abilities if a["name"] in ["solution_evaluation", "confidence_scoring", "update_payload"]][:2]
            
        elif strategy == "escalate":
            # Comprehensive evaluation before escalation
            selected = [a for a in scored_abilities if a["name"] in ["solution_evaluation", "escalation_decision", "risk_assessment", "update_payload"]][:3]
            
        elif strategy == "assisted_resolve":
            # Thorough analysis with human assistance option
            selected = [a for a in scored_abilities if a["name"] in ["solution_evaluation", "confidence_scoring", "update_payload"]][:3]
            
        elif strategy == "investigate":
            # Deep investigation mode
            selected = [a for a in scored_abilities if a["name"] in ["solution_evaluation", "risk_assessment", "update_payload"]][:3]
            
        else:  # standard_resolve
            # Balanced approach
            selected = scored_abilities[:2]  # Top 2 abilities
        
        # Add randomness for non-deterministic behavior (but weighted)
        if len(selected) > 1:
            # Small chance to reorder for variability
            if random.random() < 0.1:  # 10% chance
                random.shuffle(selected)
        
        return selected[:3]  # Max 3 abilities
    
    async def _execute_selected_abilities(self, state: AgentState, abilities: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Execute the selected abilities with adaptive orchestration"""
        
        results = {}
        mcp_calls = []
        
        for ability in abilities:
            try:
                if ability["name"] == "solution_evaluation":
                    result = await self._evaluate_solutions(state)
                elif ability["name"] == "escalation_decision":
                    result = await self._make_escalation_decision(state)
                elif ability["name"] == "update_payload":
                    result = await self._update_payload_state(state)
                elif ability["name"] == "risk_assessment":
                    result = await self._assess_risks(state)
                elif ability["name"] == "confidence_scoring":
                    result = await self._calculate_confidence_scores(state)
                else:
                    result = {"success": False, "error": f"Unknown ability: {ability['name']}"}
                
                results[ability["name"]] = result
                
                mcp_calls.append({
                    "ability": ability["name"],
                    "server_type": ability["server_type"],
                    "success": result.get("success", False),
                    "execution_time_ms": result.get("execution_time_ms", 0),
                    "relevance_score": ability.get("relevance_score", 0)
                })
                
            except Exception as e:
                results[ability["name"]] = {"success": False, "error": str(e)}
                mcp_calls.append({
                    "ability": ability["name"],
                    "server_type": ability["server_type"],
                    "success": False,
                    "error": str(e)
                })
        
        return {"results": results, "mcp_calls": mcp_calls}
    
    async def _evaluate_solutions(self, state: AgentState) -> Dict[str, Any]:
        """Evaluate potential solutions using enhanced decision-making prompts"""
        
        start_time = datetime.utcnow()
        
        try:
            # Use enhanced prompting for solution evaluation
            try:
                from ..utils.prompt_manager import enhanced_prompt_manager
                prompts = enhanced_prompt_manager.get_prompt("decide", state)
                
                response = await llm_client.generate_response(
                    prompts["user_prompt"],
                    prompts["system_prompt"],
                    max_tokens=1000
                )
                
                if response.success:
                    import json
                    try:
                        decision_data = json.loads(response.content)
                        
                        # Track prompt effectiveness
                        enhanced_prompt_manager.track_prompt_effectiveness(
                            "decide",
                            True,
                            decision_data.get("strategy_confidence", 0.8)
                        )
                        
                        # Extract solution scores from the decision data
                        solution_analysis = decision_data.get("solution_analysis", {})
                        execution_time = (datetime.utcnow() - start_time).total_seconds() * 1000
                        
                        return {
                            "success": True,
                            "result": {
                                "enhanced_decision": decision_data,
                                "primary_solution_confidence": solution_analysis.get("primary_solution_confidence", 0.8) * 100,
                                "recommended_strategy": decision_data.get("recommended_strategy", "standard_resolve")
                            },
                            "execution_time_ms": execution_time
                        }
                    except json.JSONDecodeError:
                        # Track prompt failure and fall back
                        enhanced_prompt_manager.track_prompt_effectiveness("decide", False, 0.5)
                        pass
            except ImportError:
                pass
            
            # Fallback to original solution evaluation
            kb_results = state.payload.knowledge_base_results or []
            context = await self._analyze_decision_context(state)
            
            solution_scores = {}
            
            for result in kb_results:
                score = result.get("relevance_score", 0.5)
                
                # Adjust score based on context
                if context["customer_tier"] == "enterprise" and result.get("difficulty") == "easy":
                    score += 0.1  # Enterprise customers get easy solutions prioritized
                
                if context["sla_risk"] == "high" and result.get("estimated_time", 60) <= 30:
                    score += 0.15  # Prioritize quick solutions for SLA risk
                
                if context["complexity_score"] <= 3 and result.get("solution_type") == "step_by_step":
                    score += 0.1  # Simple issues get step-by-step guides
                
                # Convert to 0-100 scale
                solution_scores[result["id"]] = min(score * 100, 100)
            
            # If no KB results, create default scores
            if not solution_scores:
                solution_scores = {
                    "default_resolution": 75,
                    "escalation": 60,
                    "investigation": 50
                }
            
            execution_time = (datetime.utcnow() - start_time).total_seconds() * 1000
            
            return {
                "success": True,
                "result": solution_scores,
                "execution_time_ms": execution_time
            }
            
        except Exception as e:
            execution_time = (datetime.utcnow() - start_time).total_seconds() * 1000
            return {
                "success": False,
                "error": str(e),
                "execution_time_ms": execution_time
            }
    
    async def _make_escalation_decision(self, state: AgentState) -> Dict[str, Any]:
        """Make intelligent escalation decision"""
        
        start_time = datetime.utcnow()
        
        try:
            context = await self._analyze_decision_context(state)
            
            # Calculate escalation score
            escalation_score = 0
            
            # Customer tier factors
            if context["customer_tier"] == "enterprise":
                escalation_score += 30
            elif context["customer_tier"] == "premium":
                escalation_score += 15
            
            # Issue complexity factors  
            escalation_score += context["complexity_score"] * 8  # 0-80 points
            
            # SLA risk factors
            if context["sla_risk"] == "high":
                escalation_score += 25
            elif context["sla_risk"] == "medium":
                escalation_score += 10
            
            # Knowledge base confidence
            if context["kb_high_relevance"] == 0:
                escalation_score += 20  # No good solutions found
            
            # Priority factors
            priority_weights = {"low": 0, "medium": 5, "high": 15, "critical": 25}
            escalation_score += priority_weights.get(context["priority"], 5)
            
            # Escalation indicators
            escalation_score += context["escalation_indicators"] * 10
            
            # Decision threshold: escalate if score > 90
            should_escalate = escalation_score > 90
            
            execution_time = (datetime.utcnow() - start_time).total_seconds() * 1000
            
            return {
                "success": True,
                "result": should_escalate,
                "execution_time_ms": execution_time,
                "escalation_score": escalation_score,
                "reasoning": await self._generate_escalation_reasoning(escalation_score, context)
            }
            
        except Exception as e:
            execution_time = (datetime.utcnow() - start_time).total_seconds() * 1000
            return {
                "success": False,
                "error": str(e),
                "execution_time_ms": execution_time
            }
    
    async def _update_payload_state(self, state: AgentState) -> Dict[str, Any]:
        """Update payload with decision outcomes"""
        
        start_time = datetime.utcnow()
        
        try:
            # Update timestamp
            state.payload.updated_at = datetime.utcnow()
            
            # Add decision audit entry
            audit_entry = {
                "timestamp": datetime.utcnow().isoformat(),
                "stage": "DECIDE",
                "action": "decision_completed",
                "decision_strategy": getattr(self, '_last_strategy', 'unknown')
            }
            
            if not hasattr(state.payload, 'audit_trail'):
                state.payload.audit_trail = []
            state.payload.audit_trail.append(audit_entry)
            
            execution_time = (datetime.utcnow() - start_time).total_seconds() * 1000
            
            return {
                "success": True,
                "result": {"updated": True},
                "execution_time_ms": execution_time
            }
            
        except Exception as e:
            execution_time = (datetime.utcnow() - start_time).total_seconds() * 1000
            return {
                "success": False,
                "error": str(e),
                "execution_time_ms": execution_time
            }
    
    async def _assess_risks(self, state: AgentState) -> Dict[str, Any]:
        """Assess various risks in the resolution process"""
        
        start_time = datetime.utcnow()
        
        try:
            context = await self._analyze_decision_context(state)
            
            risks = {
                "sla_breach_risk": context["sla_risk"],
                "customer_satisfaction_risk": "high" if context["sentiment"] == "frustrated" else "low",
                "escalation_risk": "high" if context["escalation_indicators"] >= 3 else "medium" if context["escalation_indicators"] >= 1 else "low",
                "complexity_risk": "high" if context["complexity_score"] >= 8 else "medium" if context["complexity_score"] >= 5 else "low"
            }
            
            execution_time = (datetime.utcnow() - start_time).total_seconds() * 1000
            
            return {
                "success": True,
                "result": risks,
                "execution_time_ms": execution_time
            }
            
        except Exception as e:
            execution_time = (datetime.utcnow() - start_time).total_seconds() * 1000
            return {
                "success": False,
                "error": str(e),
                "execution_time_ms": execution_time
            }
    
    async def _calculate_confidence_scores(self, state: AgentState) -> Dict[str, Any]:
        """Calculate confidence in automated resolution"""
        
        start_time = datetime.utcnow()
        
        try:
            context = await self._analyze_decision_context(state)
            
            # Base confidence from KB results
            kb_confidence = 0.5
            if context["kb_high_relevance"] > 0:
                kb_confidence = 0.8
            if context["kb_results_count"] > 2:
                kb_confidence += 0.1
            
            # Adjust for complexity
            complexity_factor = max(0.2, 1.0 - (context["complexity_score"] / 10))
            
            # Customer tier adjustments
            tier_factor = 1.0
            if context["customer_tier"] == "enterprise":
                tier_factor = 0.9  # More cautious with enterprise
            
            final_confidence = kb_confidence * complexity_factor * tier_factor
            
            execution_time = (datetime.utcnow() - start_time).total_seconds() * 1000
            
            return {
                "success": True,
                "result": {
                    "overall_confidence": final_confidence,
                    "kb_confidence": kb_confidence,
                    "complexity_factor": complexity_factor,
                    "tier_factor": tier_factor
                },
                "execution_time_ms": execution_time
            }
            
        except Exception as e:
            execution_time = (datetime.utcnow() - start_time).total_seconds() * 1000
            return {
                "success": False,
                "error": str(e),
                "execution_time_ms": execution_time
            }
    
    async def _evaluate_and_decide(self, state: AgentState, execution_results: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """Evaluate all results and make final strategic decisions"""
        
        results = execution_results.get("results", {})
        
        decisions = {
            "final_resolution_strategy": context["decision_strategy"],
            "escalate": False,
            "auto_resolve": False,
            "requires_human_review": False,
            "confidence_level": "medium"
        }
        
        # Extract key results
        solution_scores = results.get("solution_evaluation", {}).get("result", {})
        escalation_result = results.get("escalation_decision", {})
        confidence_result = results.get("confidence_scoring", {}).get("result", {})
        
        # Make escalation decision
        if escalation_result.get("success") and escalation_result.get("result"):
            decisions["escalate"] = True
            decisions["escalation_reasoning"] = escalation_result.get("reasoning", "High complexity or priority")
        
        # Make auto-resolution decision
        if solution_scores:
            # Handle both enhanced prompt results and traditional numeric scores
            try:
                if isinstance(list(solution_scores.values())[0], dict):
                    # Enhanced prompt result - extract confidence from nested structure
                    max_score = solution_scores.get("primary_solution_confidence", 0)
                else:
                    # Traditional numeric scores
                    max_score = max(solution_scores.values()) if solution_scores else 0
                    
                if max_score > 85 and confidence_result.get("overall_confidence", 0.5) > 0.8:
                    decisions["auto_resolve"] = True
                    decisions["confidence_level"] = "high"
            except (TypeError, ValueError, IndexError):
                # Fallback if we can't determine score type
                decisions["confidence_level"] = "medium"
        
        # Determine if human review is needed
        if not decisions["escalate"] and not decisions["auto_resolve"]:
            decisions["requires_human_review"] = True
        
        return decisions
    
    async def _apply_decisions_to_state(self, state: AgentState, decisions: Dict[str, Any]) -> None:
        """Apply the final decisions to the agent state"""
        
        # Store decisions in payload
        state.payload.solution_scores = decisions
        
        # Set escalation flag if needed
        if decisions.get("escalate"):
            state.escalated = True
        
        # Set human review flag if needed
        if decisions.get("requires_human_review"):
            state.requires_human_input = True
        
        # Store decision strategy for next stages
        self._last_strategy = decisions.get("final_resolution_strategy", "standard")
    
    async def _calculate_escalation_indicators(self, state: AgentState) -> int:
        """Calculate number of escalation indicators present"""
        
        indicators = 0
        
        # Check for escalation keywords in query
        escalation_keywords = ["urgent", "emergency", "critical", "losing money", "can't work", "broken"]
        if any(keyword in state.payload.query.lower() for keyword in escalation_keywords):
            indicators += 1
        
        # Check customer history
        enriched = state.payload.enriched_records or {}
        if enriched.get("previous_tickets", 0) > 2:
            indicators += 1
        
        if enriched.get("satisfaction_score", 5.0) < 3.0:
            indicators += 1
        
        # Check for technical complexity
        customer_answers = state.payload.customer_answers or {}
        if customer_answers.get("error_message"):
            indicators += 1
        
        return indicators
    
    async def _generate_escalation_reasoning(self, score: int, context: Dict[str, Any]) -> str:
        """Generate human-readable escalation reasoning"""
        
        reasons = []
        
        if context["customer_tier"] == "enterprise":
            reasons.append("Enterprise customer")
        
        if context["complexity_score"] >= 7:
            reasons.append("High complexity issue")
        
        if context["sla_risk"] == "high":
            reasons.append("SLA breach risk")
        
        if context["priority"] == "critical":
            reasons.append("Critical priority")
        
        if context["kb_high_relevance"] == 0:
            reasons.append("No high-confidence solutions found")
        
        return f"Escalation score: {score}/100. Factors: {', '.join(reasons) if reasons else 'Standard escalation criteria met'}"
