"""
Mock MCP Servers for testing and development
"""

import asyncio
import time
import random
from typing import Dict, Any, List
from datetime import datetime


class MockAtlasServer:
    """Mock ATLAS server for entity extraction, knowledge base, and escalation decisions"""
    
    @staticmethod
    async def execute_ability(ability_name: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Execute ability on mock ATLAS server"""
        
        # Simulate processing delay
        await asyncio.sleep(random.uniform(0.1, 0.3))
        
        if ability_name == "extract_entities":
            return await MockAtlasServer._mock_extract_entities(parameters)
        elif ability_name == "clarify_question":
            return await MockAtlasServer._mock_clarify_question(parameters)
        elif ability_name == "extract_answer":
            return await MockAtlasServer._mock_extract_answer(parameters)
        elif ability_name == "knowledge_base_search":
            return await MockAtlasServer._mock_knowledge_base_search(parameters)
        elif ability_name == "escalation_decision":
            return await MockAtlasServer._mock_escalation_decision(parameters)
        elif ability_name == "update_ticket":
            return await MockAtlasServer._mock_update_ticket(parameters)
        elif ability_name == "close_ticket":
            return await MockAtlasServer._mock_close_ticket(parameters)
        elif ability_name == "execute_api_calls":
            return await MockAtlasServer._mock_execute_api_calls(parameters)
        elif ability_name == "trigger_notifications":
            return await MockAtlasServer._mock_trigger_notifications(parameters)
        else:
            return {
                "success": False,
                "error": f"Unknown ability: {ability_name}",
                "execution_time_ms": 50
            }
    
    @staticmethod
    async def _mock_extract_entities(parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Mock entity extraction"""
        query = parameters.get("query", "")
        
        entities = {
            "product": None,
            "account_id": None,
            "order_number": None,
            "amounts": [],
            "dates": [],
            "issue_type": "general",
            "error_codes": [],
            "confidence": 0.85
        }
        
        # Extract realistic entities based on query content
        if "api" in query.lower():
            entities["issue_type"] = "technical"
            entities["error_codes"] = ["API_500", "TIMEOUT"]
            
        if "billing" in query.lower() or "charged" in query.lower():
            entities["issue_type"] = "billing"
            if "$" in query:
                import re
                amounts = re.findall(r'\$[\d,]+', query)
                entities["amounts"] = amounts
                
        if "order" in query.lower():
            entities["order_number"] = "ORD-78910"
            
        if "account" in query.lower():
            entities["account_id"] = "ACC-12345"
            
        if any(word in query.lower() for word in ["error", "broken", "not working"]):
            entities["issue_type"] = "technical"
            
        return entities
    
    @staticmethod
    async def _mock_clarify_question(parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Mock clarification question generation"""
        query = parameters.get("query", "")
        
        questions = []
        
        if "billing" in query.lower():
            questions.extend([
                "Could you provide your order number?",
                "When did you first notice this charge?"
            ])
        elif "error" in query.lower():
            questions.extend([
                "What specific error message are you seeing?",
                "When did this issue first occur?"
            ])
        elif "api" in query.lower():
            questions.extend([
                "What is the exact error response you're receiving?",
                "Are you using the correct API endpoint?"
            ])
        else:
            questions.append("Could you provide more details about your issue?")
        
        return questions[:2]  # Limit to 2 questions
    
    @staticmethod
    async def _mock_extract_answer(parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Mock answer extraction from customer response"""
        
        # Simulate extracting structured answers
        structured_answer = {
            "order_number": "ORD-78910",
            "error_message": "API timeout after 30 seconds",
            "timeframe": "Started yesterday at 3 PM",
            "steps_taken": "Tried refreshing and clearing cache",
            "additional_details": "Affects only mobile app, desktop works fine"
        }
        
        return structured_answer
    
    @staticmethod
    async def _mock_knowledge_base_search(parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Mock knowledge base search"""
        query = parameters.get("query", "")
        
        # Generate realistic KB results based on query
        results = []
        
        if "api" in query.lower():
            results.extend([
                {
                    "id": "kb_api_001",
                    "title": "API Timeout Issues",
                    "relevance_score": 0.92,
                    "difficulty": "medium",
                    "estimated_time": 15,
                    "solution_type": "step_by_step",
                    "content": "Common API timeout resolution steps"
                },
                {
                    "id": "kb_api_002", 
                    "title": "API Authentication Problems",
                    "relevance_score": 0.78,
                    "difficulty": "easy",
                    "estimated_time": 10,
                    "solution_type": "quick_fix",
                    "content": "Check API key configuration"
                }
            ])
        elif "billing" in query.lower():
            results.extend([
                {
                    "id": "kb_bill_001",
                    "title": "Billing Discrepancy Resolution",
                    "relevance_score": 0.95,
                    "difficulty": "easy",
                    "estimated_time": 5,
                    "solution_type": "process",
                    "content": "Steps to resolve billing issues"
                }
            ])
        else:
            results.append({
                "id": "kb_gen_001",
                "title": "General Troubleshooting Guide",
                "relevance_score": 0.65,
                "difficulty": "easy",
                "estimated_time": 20,
                "solution_type": "guide",
                "content": "General problem resolution steps"
            })
        
        return results
    
    @staticmethod
    async def _mock_escalation_decision(parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Mock escalation decision logic"""
        
        # Simple escalation logic based on parameters
        escalate = False
        reasoning = "Standard resolution path"
        
        query = parameters.get("query", "").lower()
        priority = parameters.get("priority", "medium")
        
        if priority == "critical":
            escalate = True
            reasoning = "Critical priority requires immediate attention"
        elif "enterprise" in query or "urgent" in query:
            escalate = True
            reasoning = "Enterprise customer or urgent request"
        elif random.random() < 0.2:  # 20% random escalation for testing
            escalate = True
            reasoning = "Complex issue requiring specialist attention"
        
        return {
            "escalate": escalate,
            "reasoning": reasoning,
            "confidence": 0.87
        }
    
    @staticmethod
    async def _mock_update_ticket(parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Mock ticket update"""
        return {
            "ticket_id": parameters.get("ticket_id"),
            "status": "in_progress",
            "updated_at": datetime.utcnow().isoformat(),
            "notes": "Ticket updated by AI agent"
        }
    
    @staticmethod
    async def _mock_close_ticket(parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Mock ticket closure"""
        return {
            "ticket_id": parameters.get("ticket_id"),
            "status": "closed",
            "resolution": "Resolved via automated workflow",
            "closed_at": datetime.utcnow().isoformat()
        }
    
    @staticmethod
    async def _mock_execute_api_calls(parameters: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Mock API call execution"""
        return [
            {
                "endpoint": "/api/v1/billing/adjust",
                "method": "POST",
                "status": 200,
                "response": "Credit applied successfully",
                "timestamp": datetime.utcnow().isoformat()
            }
        ]
    
    @staticmethod
    async def _mock_trigger_notifications(parameters: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Mock notification triggering"""
        return [
            {
                "type": "email",
                "recipient": parameters.get("customer_name"),
                "status": "sent",
                "message_id": "msg_12345",
                "timestamp": datetime.utcnow().isoformat()
            }
        ]


class MockCommonServer:
    """Mock COMMON server for text processing and solution evaluation"""
    
    @staticmethod
    async def execute_ability(ability_name: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Execute ability on mock COMMON server"""
        
        # Simulate processing delay
        await asyncio.sleep(random.uniform(0.05, 0.2))
        
        if ability_name == "parse_request_text":
            return await MockCommonServer._mock_parse_request_text(parameters)
        elif ability_name == "normalize_fields":
            return await MockCommonServer._mock_normalize_fields(parameters)
        elif ability_name == "add_flags_calculations":
            return await MockCommonServer._mock_add_flags_calculations(parameters)
        elif ability_name == "solution_evaluation":
            return await MockCommonServer._mock_solution_evaluation(parameters)
        elif ability_name == "response_generation":
            return await MockCommonServer._mock_response_generation(parameters)
        else:
            return {
                "success": False,
                "error": f"Unknown ability: {ability_name}",
                "execution_time_ms": 30
            }
    
    @staticmethod
    async def _mock_parse_request_text(parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Mock request text parsing"""
        query = parameters.get("query", "")
        
        # Analyze query to determine intent, sentiment, urgency
        intent = "general_inquiry"
        sentiment = "neutral"
        urgency = "medium"
        
        query_lower = query.lower()
        
        # Intent detection
        if any(word in query_lower for word in ["bill", "charge", "refund", "payment"]):
            intent = "billing_dispute"
        elif any(word in query_lower for word in ["error", "broken", "not working", "api"]):
            intent = "technical_bug"
        elif any(word in query_lower for word in ["account", "login", "password"]):
            intent = "account_access"
        elif any(word in query_lower for word in ["how", "setup", "configure"]):
            intent = "feature_request"
        
        # Sentiment detection
        if any(word in query_lower for word in ["urgent", "critical", "emergency", "frustrated"]):
            sentiment = "frustrated"
            urgency = "high"
        elif any(word in query_lower for word in ["please", "help", "thanks"]):
            sentiment = "polite"
        
        # Urgency detection
        if any(word in query_lower for word in ["critical", "urgent", "emergency", "immediately"]):
            urgency = "critical"
        elif any(word in query_lower for word in ["soon", "asap", "today"]):
            urgency = "high"
        elif any(word in query_lower for word in ["when possible", "no rush"]):
            urgency = "low"
        
        structured_data = {
            "intent": intent,
            "sentiment": sentiment,
            "urgency": urgency,
            "key_phrases": [word for word in query.split() if len(word) > 4],
            "language": "en",
            "confidence": 0.88
        }
        
        return {
            "structured_data": structured_data,
            "confidence": 0.88
        }
    
    @staticmethod
    async def _mock_normalize_fields(parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Mock field normalization"""
        return {
            "normalized_customer_name": parameters.get("customer_name", "").title(),
            "normalized_email": parameters.get("customer_name", "").lower(),
            "normalized_priority": "standard",
            "normalization_applied": ["name_case", "email_case", "priority_mapping"]
        }
    
    @staticmethod
    async def _mock_add_flags_calculations(parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Mock flags and calculations"""
        query = parameters.get("query", "")
        
        # Calculate complexity score
        complexity_score = 3
        if len(query) > 100:
            complexity_score += 1
        if any(word in query.lower() for word in ["api", "integration", "error"]):
            complexity_score += 2
        if any(word in query.lower() for word in ["critical", "urgent"]):
            complexity_score += 1
        
        complexity_score = min(complexity_score, 10)
        
        # Determine other flags
        auto_resolvable = complexity_score <= 4 and any(word in query.lower() for word in ["password", "login", "setup"])
        sla_risk = "high" if complexity_score >= 7 else "medium" if complexity_score >= 5 else "low"
        
        flags = {
            "complexity_score": complexity_score,
            "auto_resolvable": auto_resolvable,
            "sla_risk": sla_risk,
            "requires_specialist": complexity_score >= 8
        }
        
        calculations = {
            "estimated_resolution_time": complexity_score * 10,  # minutes
            "confidence_score": 0.85,
            "risk_assessment": sla_risk
        }
        
        return {
            "flags": flags,
            "calculations": calculations
        }
    
    @staticmethod
    async def _mock_solution_evaluation(parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Mock solution evaluation"""
        
        # Generate mock solution scores
        solutions = {
            "automated_resolution": random.randint(70, 95),
            "guided_assistance": random.randint(60, 85),
            "specialist_escalation": random.randint(80, 99)
        }
        
        return {
            "success": True,
            "result": solutions,
            "execution_time_ms": random.randint(50, 200)
        }
    
    @staticmethod
    async def _mock_response_generation(parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Mock response generation"""
        customer_name = parameters.get("customer_name", "Customer")
        query = parameters.get("query", "")
        
        # Generate contextual response based on issue type
        if "billing" in query.lower():
            response = f"Dear {customer_name}, I understand your billing concern and I'm here to help resolve this for you. I've reviewed your account and will work to address this issue promptly. You should see the correction reflected within 24 hours."
        elif "api" in query.lower() or "error" in query.lower():
            response = f"Hi {customer_name}, I see you're experiencing technical difficulties with our API. I've identified the issue and our team is implementing a fix. I'll keep you updated on the progress and provide a timeline for resolution."
        elif "account" in query.lower():
            response = f"Hello {customer_name}, I understand you're having trouble accessing your account. For security purposes, I've initiated the account recovery process. Please check your email for further instructions."
        else:
            response = f"Dear {customer_name}, Thank you for reaching out. I've received your request and am working to provide you with the best possible solution. I'll follow up with detailed information shortly."
        
        return response


class MockStateServer:
    """Mock STATE server for state management operations"""
    
    @staticmethod
    async def execute_ability(ability_name: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Execute ability on mock STATE server"""
        
        # Simulate minimal delay for state operations
        await asyncio.sleep(random.uniform(0.01, 0.05))
        
        if ability_name == "accept_payload":
            return await MockStateServer._mock_accept_payload(parameters)
        elif ability_name == "store_answer":
            return await MockStateServer._mock_store_answer(parameters)
        elif ability_name == "store_data":
            return await MockStateServer._mock_store_data(parameters)
        elif ability_name == "update_payload":
            return await MockStateServer._mock_update_payload(parameters)
        elif ability_name == "output_payload":
            return await MockStateServer._mock_output_payload(parameters)
        else:
            return {
                "success": False,
                "error": f"Unknown ability: {ability_name}",
                "execution_time_ms": 10
            }
    
    @staticmethod
    async def _mock_accept_payload(parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Mock payload acceptance"""
        return {
            "accepted": True,
            "validation_status": "passed",
            "timestamp": datetime.utcnow().isoformat()
        }
    
    @staticmethod
    async def _mock_store_answer(parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Mock answer storage"""
        return {
            "stored": True,
            "storage_id": f"ans_{int(time.time())}",
            "timestamp": datetime.utcnow().isoformat()
        }
    
    @staticmethod
    async def _mock_store_data(parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Mock data storage"""
        return {
            "stored": True,
            "storage_id": f"data_{int(time.time())}",
            "timestamp": datetime.utcnow().isoformat()
        }
    
    @staticmethod
    async def _mock_update_payload(parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Mock payload update"""
        return {
            "updated": True,
            "update_id": f"upd_{int(time.time())}",
            "timestamp": datetime.utcnow().isoformat()
        }
    
    @staticmethod
    async def _mock_output_payload(parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Mock payload output"""
        return {
            "output_generated": True,
            "output_id": f"out_{int(time.time())}",
            "timestamp": datetime.utcnow().isoformat()
        }
