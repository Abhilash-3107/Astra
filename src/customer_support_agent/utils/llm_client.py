"""
LLM Client for OpenAI and Azure OpenAI integration
"""

import os
import asyncio
import time
from typing import Dict, Any, List, Optional, TYPE_CHECKING
from openai import AsyncOpenAI, AsyncAzureOpenAI
from pydantic import BaseModel

if TYPE_CHECKING:
    from ..models.state import AgentState

class LLMResponse(BaseModel):
    """Structured response from LLM"""
    content: str
    success: bool
    error: Optional[str] = None
    tokens_used: Optional[int] = None


class LLMClient:
    """OpenAI and Azure OpenAI client for customer support agent"""
    
    def __init__(
        self, 
        api_key: Optional[str] = None, 
        model: str = "gpt-4o-mini",
        azure_endpoint: Optional[str] = None,
        azure_deployment: Optional[str] = None,
        api_version: Optional[str] = None,
        use_azure: Optional[bool] = None
    ):
        # Auto-detect Azure vs OpenAI based on environment variables
        if use_azure is None:
            use_azure = bool(os.getenv("AZURE_OPENAI_ENDPOINT")) or bool(azure_endpoint)
        
        self.use_azure = use_azure
        self.model = model
        
        if self.use_azure:
            # Azure OpenAI configuration
            self.azure_endpoint = azure_endpoint or os.getenv("AZURE_OPENAI_ENDPOINT")
            self.api_key = api_key or os.getenv("AZURE_OPENAI_API_KEY")
            self.azure_deployment = azure_deployment or os.getenv("AZURE_OPENAI_DEPLOYMENT") or model
            self.api_version = api_version or os.getenv("AZURE_OPENAI_API_VERSION", "2024-02-15-preview")
            
            self.client = AsyncAzureOpenAI(
                api_key=self.api_key,
                azure_endpoint=self.azure_endpoint,
                api_version=self.api_version
            ) if self.api_key and self.azure_endpoint else None
        else:
            # Standard OpenAI configuration
            self.api_key = api_key or os.getenv("OPENAI_API_KEY")
            self.azure_endpoint = None
            self.azure_deployment = None
            self.api_version = None
            
            self.client = AsyncOpenAI(api_key=self.api_key) if self.api_key else None
        
        # Lazy import to avoid circular dependencies
        self._metrics_collector = None
        self._logger = None
    
    @property
    def metrics_collector(self):
        """Lazy load metrics collector"""
        if self._metrics_collector is None:
            try:
                from ..observability.metrics import get_metrics_collector
                self._metrics_collector = get_metrics_collector()
            except ImportError:
                self._metrics_collector = None
        return self._metrics_collector
    
    @property
    def logger(self):
        """Lazy load logger"""
        if self._logger is None:
            try:
                from ..observability.logger import get_logger
                self._logger = get_logger("llm_client")
            except ImportError:
                self._logger = None
        return self._logger
        
    async def generate_response(self, prompt: str, system_prompt: str = "", max_tokens: int = 1000) -> LLMResponse:
        """Generate a response using the LLM"""
        
        start_time = time.time()
        
        if not self.client:
            if self.use_azure:
                error_msg = "Azure OpenAI not configured - missing AZURE_OPENAI_ENDPOINT or AZURE_OPENAI_API_KEY"
            else:
                error_msg = "OpenAI API key not configured - missing OPENAI_API_KEY"
            
            error_response = LLMResponse(
                content="LLM client not configured",
                success=False,
                error=error_msg
            )
            
            # Log the failure
            if self.logger:
                self.logger.error(f"LLM call failed - {error_msg}")
            
            return error_response
        
        try:
            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": prompt})
            
            # For Azure OpenAI, use deployment name; for OpenAI, use model name
            model_param = self.azure_deployment if self.use_azure else self.model
            
            response = await self.client.chat.completions.create(
                model=model_param,
                messages=messages,
                max_tokens=max_tokens,
                temperature=0.7
            )
            
            # Calculate metrics
            duration_ms = (time.time() - start_time) * 1000
            prompt_tokens = response.usage.prompt_tokens if response.usage else 0
            completion_tokens = response.usage.completion_tokens if response.usage else 0
            total_tokens = response.usage.total_tokens if response.usage else 0
            
            # Record metrics
            if self.metrics_collector:
                self.metrics_collector.record_llm_call(
                    model=model_param,
                    prompt_tokens=prompt_tokens,
                    completion_tokens=completion_tokens,
                    duration_ms=duration_ms,
                    success=True,
                    cost_usd=self._estimate_cost(total_tokens)
                )
            
            # Log successful call
            if self.logger:
                self.logger.llm_call(
                    model=model_param,
                    prompt_tokens=prompt_tokens,
                    completion_tokens=completion_tokens,
                    execution_time_ms=duration_ms,
                    success=True,
                    provider="azure" if self.use_azure else "openai",
                    azure_deployment=self.azure_deployment if self.use_azure else None
                )
            
            return LLMResponse(
                content=response.choices[0].message.content,
                success=True,
                tokens_used=total_tokens
            )
            
        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            
            # Record failed metrics
            model_param = self.azure_deployment if self.use_azure else self.model
            if self.metrics_collector:
                self.metrics_collector.record_llm_call(
                    model=model_param,
                    prompt_tokens=0,
                    completion_tokens=0,
                    duration_ms=duration_ms,
                    success=False
                )
            
            # Log error
            if self.logger:
                self.logger.llm_call(
                    model=model_param,
                    prompt_tokens=0,
                    completion_tokens=0,
                    execution_time_ms=duration_ms,
                    success=False,
                    provider="azure" if self.use_azure else "openai",
                    azure_deployment=self.azure_deployment if self.use_azure else None,
                    error_type=type(e).__name__,
                    error_message=str(e)
                )
            
            return LLMResponse(
                content="",
                success=False,
                error=str(e)
            )
    
    def _estimate_cost(self, total_tokens: int) -> float:
        """Estimate API cost based on token usage"""
        # Rough cost estimates (as of 2024)
        if self.use_azure:
            # Azure OpenAI pricing may vary by region and deployment
            # Using similar rates to standard OpenAI as baseline
            cost_per_1k_tokens = 0.00015  # $0.15 per 1K tokens (baseline)
        else:
            # Standard OpenAI pricing for gpt-4o-mini
            cost_per_1k_tokens = 0.00015  # $0.15 per 1K tokens
        return (total_tokens / 1000) * cost_per_1k_tokens
    
    def get_client_info(self) -> Dict[str, Any]:
        """Get information about the current client configuration"""
        return {
            "provider": "azure" if self.use_azure else "openai",
            "model": self.model,
            "azure_endpoint": self.azure_endpoint,
            "azure_deployment": self.azure_deployment,
            "api_version": self.api_version,
            "configured": self.client is not None
        }
    
    async def parse_customer_request(self, query: str, customer_name: str, state: 'AgentState' = None) -> Dict[str, Any]:
        """Parse and understand customer request using enhanced prompts"""
        
        # Use enhanced prompting if state is available
        if state:
            try:
                from .prompt_manager import enhanced_prompt_manager
                prompts = enhanced_prompt_manager.get_prompt("understand", state)
                response = await self.generate_response(
                    prompts["user_prompt"], 
                    prompts["system_prompt"], 
                    max_tokens=800
                )
                
                if response.success:
                    try:
                        import json
                        parsed_data = json.loads(response.content)
                        
                        # Track prompt effectiveness
                        enhanced_prompt_manager.track_prompt_effectiveness(
                            "understand", 
                            True, 
                            parsed_data.get("confidence_overall", 0.8)
                        )
                        
                        return {
                            "structured_data": parsed_data,
                            "confidence": parsed_data.get("confidence_overall", 0.8)
                        }
                    except json.JSONDecodeError:
                        # Track prompt failure
                        enhanced_prompt_manager.track_prompt_effectiveness("understand", False, 0.5)
                        pass
            except ImportError:
                pass
        
        # Fallback to original prompt for backward compatibility
        system_prompt = """You are an expert customer support analyst. Analyze customer requests and extract key information.
        
        Return a JSON object with:
        - intent: The primary customer intent (billing, technical, account, refund, etc.)
        - sentiment: Customer sentiment (frustrated, neutral, satisfied, angry)
        - urgency: Urgency level (low, medium, high, critical)
        - key_phrases: List of important phrases from the request
        - entities: Any specific entities mentioned (amounts, dates, product names)
        - language: Detected language
        - confidence: Your confidence in the analysis (0.0-1.0)
        """
        
        prompt = f"""Customer: {customer_name}
Request: {query}

Please analyze this customer support request and return the structured information as JSON."""
        
        response = await self.generate_response(prompt, system_prompt, max_tokens=500)
        
        if response.success:
            try:
                import json
                parsed_data = json.loads(response.content)
                return {
                    "structured_data": parsed_data,
                    "confidence": parsed_data.get("confidence", 0.8)
                }
            except json.JSONDecodeError:
                # Fallback to basic parsing
                return {
                    "structured_data": {
                        "intent": "general_inquiry",
                        "sentiment": "neutral",
                        "urgency": "medium",
                        "key_phrases": [word for word in query.lower().split() if len(word) > 3],
                        "language": "en",
                        "confidence": 0.6
                    },
                    "confidence": 0.6
                }
        else:
            # Fallback response
            return {
                "structured_data": {
                    "intent": "general_inquiry",
                    "sentiment": "neutral", 
                    "urgency": "medium",
                    "key_phrases": [],
                    "language": "en",
                    "confidence": 0.5
                },
                "confidence": 0.5
            }
    
    async def extract_entities(self, query: str, state: 'AgentState' = None) -> Dict[str, Any]:
        """Extract entities from customer request using enhanced prompts"""
        
        # Enhanced entity extraction is now integrated into parse_customer_request
        # This method is kept for backward compatibility
        if state:
            # Entities are already extracted in the enhanced understand prompt
            parsed = state.payload.parsed_request or {}
            if "key_entities" in parsed.get("structured_data", {}):
                return {
                    "entities": parsed["structured_data"]["key_entities"],
                    "confidence": parsed.get("confidence", 0.8)
                }
        
        # Fallback to original extraction
        system_prompt = """You are an expert at extracting entities from customer support requests.
        
        Extract and return a JSON object with:
        - product: Product or service mentioned
        - account_id: Any account IDs or references
        - order_number: Order numbers or transaction IDs
        - amounts: Monetary amounts mentioned
        - dates: Any dates referenced
        - issue_type: Type of issue (billing, technical, account, etc.)
        - contact_info: Any additional contact information
        - confidence: Confidence score (0.0-1.0)
        """
        
        prompt = f"""Please extract entities from this customer request:
        
        "{query}"
        
        Return the extracted entities as JSON."""
        
        response = await self.generate_response(prompt, system_prompt, max_tokens=400)
        
        if response.success:
            try:
                import json
                entities = json.loads(response.content)
                return {
                    "entities": entities,
                    "confidence": entities.get("confidence", 0.8)
                }
            except json.JSONDecodeError:
                pass
        
        # Fallback entity extraction using simple patterns
        import re
        entities = {
            "product": None,
            "account_id": None,
            "order_number": None,
            "amounts": re.findall(r'\$[\d,]+\.?\d*', query),
            "dates": re.findall(r'\d{1,2}[/-]\d{1,2}[/-]\d{2,4}', query),
            "issue_type": "general",
            "confidence": 0.6
        }
        
        # Simple product detection
        if any(word in query.lower() for word in ['premium', 'pro', 'basic', 'subscription']):
            entities["product"] = "subscription_service"
            
        # Simple issue type detection
        if any(word in query.lower() for word in ['bill', 'charge', 'refund', 'payment']):
            entities["issue_type"] = "billing"
        elif any(word in query.lower() for word in ['error', 'bug', 'not working', 'broken']):
            entities["issue_type"] = "technical"
            
        return {"entities": entities, "confidence": 0.6}
    
    async def generate_customer_response(self, context: Dict[str, Any], state: 'AgentState' = None) -> str:
        """Generate a customer response based on context using enhanced prompts"""
        
        # Use enhanced prompting if state is available
        if state:
            try:
                from .prompt_manager import enhanced_prompt_manager
                prompts = enhanced_prompt_manager.get_prompt("create", state)
                response = await self.generate_response(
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
                        
                        return response_data.get("response_text", response.content)
                    except json.JSONDecodeError:
                        # If not JSON, return the content directly
                        enhanced_prompt_manager.track_prompt_effectiveness("create", True, 0.8)
                        return response.content
            except ImportError:
                pass
        
        # Fallback to original prompt
        system_prompt = """You are a professional customer support agent. Generate empathetic, helpful responses.
        
        Guidelines:
        - Be professional but friendly
        - Acknowledge the customer's concern
        - Provide clear next steps
        - Be concise but thorough
        - Use the customer's name if provided
        """
        
        customer_name = context.get("customer_name", "")
        issue_type = context.get("issue_type", "general")
        resolution_actions = context.get("resolution_actions", [])
        
        prompt = f"""Generate a customer support response with this context:
        
        Customer: {customer_name}
        Issue Type: {issue_type}
        Actions Taken: {', '.join(resolution_actions) if resolution_actions else 'Initial assessment'}
        
        Please generate an appropriate response."""
        
        response = await self.generate_response(prompt, system_prompt, max_tokens=300)
        
        if response.success:
            return response.content
        else:
            # Fallback response
            greeting = f"Dear {customer_name}, " if customer_name else "Hello, "
            return f"{greeting}Thank you for contacting us. I understand your concern and I'm here to help. Let me look into this matter for you and provide a resolution. I'll get back to you shortly with more information."


# Global LLM client instance
llm_client = LLMClient()
