"""
Base stage implementation and registry
"""

import asyncio
from abc import ABC, abstractmethod
from typing import Dict, Any, List
from datetime import datetime

from ..models.state import AgentState, StageResult, StageStatus, StageMode
from ..models.config import StageConfig, AbilityConfig
from ..mcp.ability_router import AbilityRouter


class StageBase(ABC):
    """Base class for all workflow stages"""
    
    def __init__(self, config: StageConfig, ability_router: AbilityRouter):
        self.config = config
        self.ability_router = ability_router
    
    @abstractmethod
    async def execute(self, state: AgentState) -> StageResult:
        """Execute the stage logic"""
        pass
    
    async def _execute_abilities(self, state: AgentState) -> Dict[str, Any]:
        """Execute all abilities for this stage"""
        results = {}
        mcp_calls = []
        
        for ability_config in self.config.abilities:
            try:
                # Prepare parameters for the ability
                parameters = self._prepare_ability_parameters(ability_config, state)
                
                # Execute the ability
                result = await self.ability_router.execute_ability(ability_config, parameters)
                
                results[ability_config.name] = result
                mcp_calls.append({
                    "ability": ability_config.name,
                    "server_type": ability_config.server_type.value,
                    "success": result.get("success", False),
                    "execution_time_ms": result.get("execution_time_ms", 0)
                })
                
                # Update state with ability results
                self._update_state_with_result(state, ability_config.name, result)
                
            except Exception as e:
                error_result = {
                    "success": False,
                    "error": str(e),
                    "ability": ability_config.name
                }
                results[ability_config.name] = error_result
                mcp_calls.append({
                    "ability": ability_config.name,
                    "server_type": ability_config.server_type.value,
                    "success": False,
                    "error": str(e)
                })
        
        return {"results": results, "mcp_calls": mcp_calls}
    
    def _prepare_ability_parameters(self, ability_config: AbilityConfig, state: AgentState) -> Dict[str, Any]:
        """Prepare parameters for ability execution"""
        base_params = {
            "ticket_id": state.payload.ticket_id,
            "customer_name": state.payload.customer_name,
            "query": state.payload.query,
            "stage": self.config.name
        }
        
        # Add stage-specific parameters
        base_params.update(ability_config.parameters)
        
        return base_params
    
    def _update_state_with_result(self, state: AgentState, ability_name: str, result: Dict[str, Any]) -> None:
        """Update agent state with ability result"""
        if result.get("success") and "result" in result:
            ability_result = result["result"]
            
            # Store result in appropriate payload field based on ability name
            ability_to_field_mapping = {
                "parse_request_text": "parsed_request",
                "extract_entities": "extracted_entities", 
                "normalize_fields": "normalized_fields",
                "enrich_records": "enriched_records",
                "add_flags_calculations": "flags_calculations",
                "clarify_question": "clarification_questions",
                "extract_answer": "customer_answers",
                "knowledge_base_search": "knowledge_base_results",
                "solution_evaluation": "solution_scores",
                "escalation_decision": "escalation_decision",
                "update_ticket": "ticket_updates",
                "response_generation": "generated_response",
                "execute_api_calls": "api_call_results",
                "trigger_notifications": "notification_results"
            }
            
            field_name = ability_to_field_mapping.get(ability_name)
            if field_name:
                setattr(state.payload, field_name, ability_result)


class StageRegistry:
    """Registry for all available stages"""
    
    def __init__(self):
        self._stages: Dict[str, type] = {}
    
    def register(self, stage_name: str, stage_class: type) -> None:
        """Register a stage class"""
        self._stages[stage_name] = stage_class
    
    def get_stage_class(self, stage_name: str) -> type:
        """Get stage class by name"""
        return self._stages.get(stage_name)
    
    def get_available_stages(self) -> List[str]:
        """Get list of available stage names"""
        return list(self._stages.keys())


# Global stage registry
stage_registry = StageRegistry()
