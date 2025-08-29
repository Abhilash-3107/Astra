"""
RETRIEVE Stage - Search knowledge base and store relevant data (Deterministic)
"""

import asyncio
from datetime import datetime
from typing import Dict, Any, List

from ..core.stages import StageBase
from ..models.state import AgentState, StageResult, StageStatus
from ..utils.llm_client import llm_client


class RetrieveStage(StageBase):
    """Stage 6: RETRIEVE - Search knowledge base and store data (Deterministic)"""
    
    async def execute(self, state: AgentState) -> StageResult:
        """Execute the RETRIEVE stage logic"""
        
        stage_result = StageResult(
            stage_name="RETRIEVE",
            status=StageStatus.RUNNING,
            started_at=datetime.utcnow()
        )
        
        try:
            # Execute both abilities in sequence (deterministic)
            search_result = await self._knowledge_base_search(state)
            store_result = await self._store_data(state)
            
            abilities_executed = []
            mcp_calls = []
            
            # Process knowledge_base_search result
            if search_result["success"]:
                abilities_executed.append("knowledge_base_search")
                state.payload.knowledge_base_results = search_result["result"]
                
                mcp_calls.append({
                    "ability": "knowledge_base_search",
                    "server_type": "atlas",
                    "success": True,
                    "execution_time_ms": search_result.get("execution_time_ms", 0)
                })
                
                results_count = len(search_result["result"]) if search_result["result"] else 0
                state.payload.add_stage_note("RETRIEVE", f"Found {results_count} knowledge base articles")
            else:
                mcp_calls.append({
                    "ability": "knowledge_base_search",
                    "server_type": "atlas",
                    "success": False,
                    "error": search_result.get("error", "Knowledge base search failed")
                })
            
            # Process store_data result
            if store_result["success"]:
                abilities_executed.append("store_data")
                
                mcp_calls.append({
                    "ability": "store_data",
                    "server_type": "state",
                    "success": True,
                    "execution_time_ms": store_result.get("execution_time_ms", 0)
                })
                
                state.payload.add_stage_note("RETRIEVE", "Knowledge base data stored successfully")
            else:
                mcp_calls.append({
                    "ability": "store_data",
                    "server_type": "state",
                    "success": False,
                    "error": store_result.get("error", "Data storage failed")
                })
            
            # Update stage result
            stage_result.abilities_executed = abilities_executed
            stage_result.mcp_calls = mcp_calls
            
            # Mark as completed if search succeeded
            if "knowledge_base_search" in abilities_executed:
                stage_result.status = StageStatus.COMPLETED
            else:
                stage_result.status = StageStatus.FAILED
                stage_result.error_message = "Knowledge base search failed"
                state.record_error("RETRIEVE stage: Knowledge base search failed")
                
        except Exception as e:
            stage_result.status = StageStatus.FAILED
            stage_result.error_message = str(e)
            state.record_error(f"RETRIEVE stage exception: {str(e)}")
        
        finally:
            stage_result.completed_at = datetime.utcnow()
            stage_result.execution_time_ms = int(
                (stage_result.completed_at - stage_result.started_at).total_seconds() * 1000
            )
        
        return stage_result
    
    async def _knowledge_base_search(self, state: AgentState) -> Dict[str, Any]:
        """Search knowledge base for relevant solutions (ATLAS server)"""
        
        start_time = datetime.utcnow()
        
        try:
            # Build search context from all available information
            search_context = await self._build_search_context(state)
            
            # Perform intelligent knowledge base search
            search_results = await self._perform_kb_search(search_context)
            
            # Rank and filter results
            ranked_results = await self._rank_search_results(search_results, search_context)
            
            execution_time = (datetime.utcnow() - start_time).total_seconds() * 1000
            
            return {
                "success": True,
                "result": ranked_results,
                "execution_time_ms": execution_time,
                "server_type": "atlas",
                "ability": "knowledge_base_search"
            }
            
        except Exception as e:
            execution_time = (datetime.utcnow() - start_time).total_seconds() * 1000
            return {
                "success": False,
                "error": str(e),
                "execution_time_ms": execution_time,
                "server_type": "atlas",
                "ability": "knowledge_base_search"
            }
    
    async def _store_data(self, state: AgentState) -> Dict[str, Any]:
        """Store retrieved knowledge base data (STATE server)"""
        
        start_time = datetime.utcnow()
        
        try:
            # Validate that we have knowledge base results to store
            if not state.payload.knowledge_base_results:
                execution_time = (datetime.utcnow() - start_time).total_seconds() * 1000
                return {
                    "success": False,
                    "error": "No knowledge base results to store",
                    "execution_time_ms": execution_time,
                    "server_type": "state",
                    "ability": "store_data"
                }
            
            # Update payload metadata
            state.payload.updated_at = datetime.utcnow()
            
            # Create retrieval summary
            results = state.payload.knowledge_base_results
            summary = {
                "total_results": len(results),
                "high_relevance_count": len([r for r in results if r.get("relevance_score", 0) > 0.8]),
                "retrieved_at": datetime.utcnow().isoformat(),
                "search_categories": list(set(r.get("category", "general") for r in results))
            }
            
            # Add to audit trail
            audit_entry = {
                "timestamp": datetime.utcnow().isoformat(),
                "stage": "RETRIEVE",
                "action": "kb_data_stored",
                "results_count": len(results),
                "summary": summary
            }
            
            if not hasattr(state.payload, 'audit_trail'):
                state.payload.audit_trail = []
            state.payload.audit_trail.append(audit_entry)
            
            execution_time = (datetime.utcnow() - start_time).total_seconds() * 1000
            
            return {
                "success": True,
                "result": summary,
                "execution_time_ms": execution_time,
                "server_type": "state",
                "ability": "store_data"
            }
            
        except Exception as e:
            execution_time = (datetime.utcnow() - start_time).total_seconds() * 1000
            return {
                "success": False,
                "error": str(e),
                "execution_time_ms": execution_time,
                "server_type": "state",
                "ability": "store_data"
            }
    
    async def _build_search_context(self, state: AgentState) -> Dict[str, Any]:
        """Build comprehensive search context from all available data"""
        
        # Get analysis from previous stages
        parsed_data = state.payload.parsed_request or {}
        entities = state.payload.extracted_entities or {"entities": {}}
        customer_answers = state.payload.customer_answers or {}
        
        # Extract search terms
        search_terms = []
        
        # Primary query terms
        search_terms.extend(state.payload.query.split())
        
        # Intent-based terms
        intent = parsed_data.get("structured_data", {}).get("intent", "")
        if intent:
            search_terms.append(intent)
        
        # Issue type
        issue_type = entities.get("entities", {}).get("issue_type", "")
        if issue_type:
            search_terms.append(issue_type)
        
        # Error messages from customer answers (handle both dict and string formats)
        if customer_answers:
            if isinstance(customer_answers, dict):
                if "error_message" in customer_answers:
                    search_terms.append(str(customer_answers["error_message"]))
                # Add other structured answer fields
                for key, value in customer_answers.items():
                    if value and isinstance(value, str):
                        search_terms.append(value)
            elif isinstance(customer_answers, str):
                search_terms.append(customer_answers)
        
        # Product information
        product = entities.get("entities", {}).get("product", "")
        if product:
            search_terms.append(product)
        
        # Build context with safe defaults
        context = {
            "search_terms": list(set([term for term in search_terms if term and isinstance(term, str)])),  # Remove duplicates and filter valid strings
            "issue_type": issue_type or "general",
            "customer_tier": "standard",
            "complexity_score": 3,
            "priority": state.payload.priority.value,
            "has_error_code": bool(customer_answers and (
                (isinstance(customer_answers, dict) and customer_answers.get("error_message")) or
                (isinstance(customer_answers, str) and "error" in customer_answers.lower())
            )),
            "query_length": len(state.payload.query)
        }
        
        # Safely get enriched records
        if state.payload.enriched_records and isinstance(state.payload.enriched_records, dict):
            context["customer_tier"] = state.payload.enriched_records.get("customer_tier", "standard")
        
        # Safely get complexity score
        if state.payload.flags_calculations and isinstance(state.payload.flags_calculations, dict):
            flags = state.payload.flags_calculations.get("flags", {})
            if isinstance(flags, dict):
                context["complexity_score"] = flags.get("complexity_score", 3)
        
        return context
    
    async def _perform_kb_search(self, context: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Perform knowledge base search based on context"""
        
        # Simulate comprehensive knowledge base with realistic articles
        knowledge_base = [
            {
                "id": "KB_001",
                "title": "Billing Issue Resolution Guide",
                "content": "For billing disputes and refund requests, verify payment method and process according to company policy...",
                "category": "billing",
                "tags": ["billing", "refund", "payment", "dispute"],
                "solution_type": "process_guide",
                "difficulty": "easy",
                "estimated_time": 15
            },
            {
                "id": "KB_002", 
                "title": "API Integration Troubleshooting",
                "content": "When API calls return 500 errors, check server status, verify authentication, and implement retry logic...",
                "category": "technical",
                "tags": ["api", "500", "timeout", "integration", "error"],
                "solution_type": "technical_fix",
                "difficulty": "medium",
                "estimated_time": 45
            },
            {
                "id": "KB_003",
                "title": "Password Reset Procedure",
                "content": "To reset passwords, navigate to account settings, click 'Reset Password', and follow email instructions...",
                "category": "account",
                "tags": ["password", "reset", "login", "account"],
                "solution_type": "step_by_step",
                "difficulty": "easy",
                "estimated_time": 5
            },
            {
                "id": "KB_004",
                "title": "Enterprise Customer Priority Handling",
                "content": "Enterprise customers receive 4-hour SLA for critical issues. Escalate immediately for API outages...",
                "category": "process",
                "tags": ["enterprise", "sla", "priority", "escalation"],
                "solution_type": "process_guide",
                "difficulty": "easy",
                "estimated_time": 10
            },
            {
                "id": "KB_005",
                "title": "Account Cancellation and Refunds",
                "content": "For cancellation requests, verify customer identity, process final billing, and initiate refund if applicable...",
                "category": "billing",
                "tags": ["cancellation", "refund", "account", "billing"],
                "solution_type": "process_guide", 
                "difficulty": "medium",
                "estimated_time": 30
            }
        ]
        
        # Score each article based on context
        search_results = []
        for article in knowledge_base:
            score = await self._calculate_relevance_score(article, context)
            if score > 0.3:  # Only include relevant results
                article_result = article.copy()
                article_result["relevance_score"] = score
                search_results.append(article_result)
        
        return search_results
    
    async def _calculate_relevance_score(self, article: Dict[str, Any], context: Dict[str, Any]) -> float:
        """Calculate relevance score for an article based on search context"""
        
        score = 0.0
        
        # Term matching (40% of score)
        search_terms = [term.lower() for term in context["search_terms"]]
        article_text = (article["title"] + " " + article["content"] + " " + " ".join(article["tags"])).lower()
        
        matched_terms = sum(1 for term in search_terms if term in article_text)
        if search_terms:
            score += 0.4 * (matched_terms / len(search_terms))
        
        # Category matching (30% of score)
        if article["category"] == context["issue_type"]:
            score += 0.3
        elif context["issue_type"] in article["tags"]:
            score += 0.2
        
        # Priority and customer tier matching (20% of score)
        if context["customer_tier"] == "enterprise" and "enterprise" in article["tags"]:
            score += 0.15
        if context["priority"] in ["high", "critical"] and article["difficulty"] == "easy":
            score += 0.1  # Prefer easy solutions for urgent issues
        
        # Error code specific matching (10% of score)
        if context["has_error_code"] and any(tag in article["tags"] for tag in ["error", "500", "timeout"]):
            score += 0.1
        
        return min(score, 1.0)  # Cap at 1.0
    
    async def _rank_search_results(self, results: List[Dict[str, Any]], context: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Rank and filter search results"""
        
        # Sort by relevance score
        sorted_results = sorted(results, key=lambda x: x["relevance_score"], reverse=True)
        
        # Limit to top 5 results
        top_results = sorted_results[:5]
        
        # Add ranking metadata
        for i, result in enumerate(top_results):
            result["rank"] = i + 1
            result["search_context"] = {
                "matched_on": context["issue_type"],
                "customer_tier": context["customer_tier"],
                "complexity": context["complexity_score"]
            }
        
        return top_results
