"""
Enhanced Prompt Management System for Customer Support Agent
"""

from typing import Dict, Any, List, Optional
from abc import ABC, abstractmethod
from datetime import datetime
import json

from ..models.state import AgentState
from ..models.payload import CustomerPayload, TicketPriority


class PromptTemplate(ABC):
    """Base class for prompt templates"""
    
    @abstractmethod
    def render(self, state: AgentState, **kwargs) -> Dict[str, str]:
        """Render the prompt with context"""
        pass
    
    def _format_customer_context(self, state: AgentState) -> str:
        """Format customer context for prompts"""
        payload = state.payload
        enriched = payload.enriched_records or {}
        
        return f"""
CUSTOMER PROFILE:
- Name: {payload.customer_name}
- Email: {payload.email}
- Tier: {enriched.get('customer_tier', 'standard')}
- Account Status: {enriched.get('account_status', 'active')}
- Previous Tickets: {enriched.get('previous_tickets', 0)}
- Satisfaction Score: {enriched.get('satisfaction_score', 4.0)}/5.0
- Priority Level: {payload.priority.value}

TICKET CONTEXT:
- Ticket ID: {payload.ticket_id}
- Created: {payload.created_at.strftime('%Y-%m-%d %H:%M:%S')}
- Query: "{payload.query}"
""".strip()
    
    def _format_issue_analysis(self, state: AgentState) -> str:
        """Format issue analysis context"""
        parsed = state.payload.parsed_request or {}
        entities = state.payload.extracted_entities or {"entities": {}}
        flags = state.payload.flags_calculations or {"flags": {}, "calculations": {}}
        
        structured_data = parsed.get("structured_data", {})
        
        return f"""
ISSUE ANALYSIS:
- Intent: {structured_data.get('intent', 'unknown')}
- Sentiment: {structured_data.get('sentiment', 'neutral')}
- Urgency: {structured_data.get('urgency', 'medium')}
- Issue Type: {entities.get('entities', {}).get('issue_type', 'general')}
- Complexity Score: {flags.get('flags', {}).get('complexity_score', 3)}/10
- Auto-Resolvable: {flags.get('flags', {}).get('auto_resolvable', False)}
- SLA Risk: {flags.get('flags', {}).get('sla_risk', 'low')}
""".strip()
    
    def _format_resolution_context(self, state: AgentState) -> str:
        """Format resolution context"""
        kb_results = state.payload.knowledge_base_results or []
        customer_answers = state.payload.customer_answers or {}
        
        return f"""
RESOLUTION CONTEXT:
- KB Results Available: {len(kb_results)}
- High Relevance Solutions: {len([r for r in kb_results if r.get('relevance_score', 0) > 0.8])}
- Customer Provided Details: {bool(customer_answers)}
- Error Information Available: {bool(customer_answers.get('error_message'))}
- Order Information Available: {bool(customer_answers.get('order_number'))}
""".strip()


class UnderstandPromptTemplate(PromptTemplate):
    """Enhanced prompts for UNDERSTAND stage"""
    
    def render(self, state: AgentState, **kwargs) -> Dict[str, str]:
        customer_context = self._format_customer_context(state)
        
        system_prompt = f"""You are an expert customer support analyst with advanced NLP capabilities and deep business context awareness.

{customer_context}

ANALYSIS FRAMEWORK:
You must perform comprehensive analysis using structured reasoning:

1. INTENT CLASSIFICATION (Primary Task):
   - Categorize into specific business intents: billing_dispute, technical_bug, account_access, 
     refund_request, feature_request, product_inquiry, escalation_request, praise_feedback, 
     cancellation_request, integration_support, data_export, security_concern
   - Consider customer tier and history for intent refinement
   - Assess intent confidence based on linguistic clarity

2. SENTIMENT & EMOTIONAL STATE:
   - Detect: frustrated, urgent, confused, satisfied, angry, neutral, appreciative, concerned
   - Identify sentiment indicators (specific phrases showing emotion)
   - Consider cultural and communication style factors

3. URGENCY ASSESSMENT:
   - critical: System down, security breach, revenue-blocking
   - high: Major functionality impaired, enterprise customer issues
   - medium: Feature not working, standard customer concerns  
   - low: General questions, feature requests, minor issues

4. COMPLEXITY ANALYSIS:
   - Rate 1-10 based on: technical depth, system integration needs, policy complexity
   - Identify complexity factors: multiple systems, technical terminology, edge cases

5. BUSINESS IMPACT EVALUATION:
   - Revenue impact potential
   - Customer relationship risk
   - Operational complexity

ENHANCED OUTPUT SCHEMA:
Return a JSON object with this exact structure:
{{
  "intent": "specific_intent_category",
  "intent_confidence": 0.95,
  "intent_reasoning": "why this intent was chosen",
  "sentiment": "emotional_state", 
  "sentiment_indicators": ["frustrated language", "urgent tone"],
  "urgency": "critical|high|medium|low",
  "urgency_reasoning": "business impact and linguistic cues",
  "complexity_score": 7,
  "complexity_factors": ["technical_terminology", "integration_required"],
  "key_entities": {{
    "product_mentioned": "specific_product_name",
    "error_codes": ["ERR001", "ERR002"],
    "financial_amounts": ["$99.99"],
    "dates_mentioned": ["2024-01-15"],
    "account_references": ["account_id_123"],
    "technical_terms": ["API", "webhook", "authentication"]
  }},
  "escalation_signals": ["enterprise_customer", "repeated_issue", "security_concern"],
  "business_impact": {{
    "revenue_risk": "high|medium|low",
    "relationship_risk": "high|medium|low", 
    "operational_complexity": "high|medium|low"
  }},
  "recommended_approach": "auto_resolve|assisted_resolve|escalate|investigate",
  "confidence_overall": 0.92,
  "reasoning_chain": [
    "Customer used technical terms indicating API integration issue",
    "Enterprise tier customer with high relationship value",
    "Previous tickets suggest ongoing integration challenges"
  ]
}}

REASONING APPROACH:
1. Analyze language patterns and terminology depth
2. Cross-reference with customer tier and history  
3. Assess business criticality and relationship impact
4. Determine optimal resolution pathway
5. Validate confidence through multiple signals"""

        user_prompt = f"""Analyze this customer support request comprehensively:

Customer Query: "{state.payload.query}"

Perform deep analysis following the framework above and return the structured JSON response."""

        return {
            "system_prompt": system_prompt,
            "user_prompt": user_prompt
        }


class DecidePromptTemplate(PromptTemplate):
    """Enhanced prompts for DECIDE stage decision making"""
    
    def render(self, state: AgentState, **kwargs) -> Dict[str, str]:
        customer_context = self._format_customer_context(state)
        issue_analysis = self._format_issue_analysis(state)
        resolution_context = self._format_resolution_context(state)
        
        # Get available solutions
        kb_results = state.payload.knowledge_base_results or []
        solutions_summary = self._format_solutions(kb_results)
        
        system_prompt = f"""You are a senior customer success strategist and decision-making expert responsible for determining optimal resolution strategies.

{customer_context}

{issue_analysis}

{resolution_context}

{solutions_summary}

STRATEGIC DECISION FRAMEWORK:

Phase 1 - BUSINESS IMPACT ASSESSMENT:
Evaluate the complete business context:
- Customer Lifetime Value Impact
- Revenue Risk Assessment  
- Relationship Preservation Priority
- SLA Compliance Requirements
- Operational Resource Allocation

Phase 2 - SOLUTION CONFIDENCE EVALUATION:
Analyze available resolution options:
- Knowledge Base Solution Relevance (0-100 score)
- Historical Success Rates for Similar Issues
- Solution Complexity vs Customer Technical Level
- Implementation Risk Factors
- Time-to-Resolution Estimates

Phase 3 - STRATEGIC PATHWAY SELECTION:
Choose optimal approach based on multi-factor analysis:

a) AUTO_RESOLVE Strategy:
   - High solution confidence (>85%)
   - Low complexity score (<5/10)
   - Standard/Premium customers
   - Proven solution track record

b) ASSISTED_RESOLVE Strategy:
   - Medium solution confidence (60-85%)
   - Moderate complexity (5-7/10)
   - Customer guidance beneficial
   - Multi-step resolution process

c) ESCALATE Strategy:
   - Low solution confidence (<60%)
   - High complexity (>7/10)
   - Enterprise customers
   - High business impact
   - Policy/security implications

d) INVESTIGATE Strategy:
   - Insufficient information
   - Novel/complex technical issues
   - Multi-system problems
   - Requires specialized expertise

Phase 4 - RISK MITIGATION PLANNING:
- Identify potential failure points
- Define fallback escalation paths
- Set success metrics and timeouts
- Plan customer communication strategy

DECISION OUTPUT SCHEMA:
{{
  "recommended_strategy": "auto_resolve|assisted_resolve|escalate|investigate",
  "strategy_confidence": 0.87,
  "business_justification": {{
    "customer_value_impact": "high|medium|low",
    "revenue_risk": "high|medium|low", 
    "relationship_priority": "critical|important|standard",
    "sla_compliance_risk": "high|medium|low"
  }},
  "solution_analysis": {{
    "primary_solution_confidence": 0.92,
    "solution_complexity": 4,
    "estimated_resolution_time": "15_minutes",
    "success_probability": 0.89,
    "risk_factors": ["solution_untested_on_this_version"]
  }},
  "decision_reasoning": [
    "High KB relevance score (92%) for billing dispute resolution",
    "Premium customer tier requires careful handling",
    "Solution has 89% historical success rate for similar cases",
    "Low complexity allows for automated resolution with monitoring"
  ],
  "execution_plan": {{
    "primary_actions": ["apply_billing_credit", "send_confirmation_email"],
    "monitoring_points": ["customer_acknowledgment", "billing_system_update"],
    "fallback_triggers": ["customer_dissatisfaction", "technical_failure"],
    "escalation_path": "billing_specialist_team"
  }},
  "success_metrics": {{
    "target_resolution_time": "20_minutes",
    "customer_satisfaction_threshold": 4.0,
    "first_contact_resolution": true
  }},
  "communication_strategy": {{
    "tone": "professional_empathetic",
    "detail_level": "moderate",
    "proactive_updates": true,
    "follow_up_required": false
  }}
}}

EXAMPLES OF EXCELLENT DECISIONS:

Example 1 - Auto-Resolve:
Enterprise customer, billing discrepancy, high-confidence KB solution (95%), historical success rate 94%
→ AUTO_RESOLVE with proactive monitoring and immediate escalation triggers

Example 2 - Escalate:
Technical integration issue, complex multi-system problem, enterprise customer, no clear KB solutions
→ ESCALATE to technical team with detailed context and timeline commitments

Use structured reasoning and consider all factors holistically."""

        user_prompt = f"""Based on the complete context provided, make the optimal strategic decision for this customer support case.

Current Decision Context:
- Stage: DECIDE (Critical decision point)
- Available Information: Complete customer profile, issue analysis, and solution options
- Decision Impact: High (affects customer satisfaction, operational efficiency, and business outcomes)

Apply the Strategic Decision Framework and provide your comprehensive decision analysis in the specified JSON format."""

        return {
            "system_prompt": system_prompt,
            "user_prompt": user_prompt
        }
    
    def _format_solutions(self, kb_results: List[Dict[str, Any]]) -> str:
        """Format available solutions for decision making"""
        if not kb_results:
            return "AVAILABLE SOLUTIONS: No specific solutions found in knowledge base"
        
        solutions_text = "AVAILABLE SOLUTIONS:\n"
        for i, result in enumerate(kb_results[:5], 1):
            solutions_text += f"""
Solution {i}:
- Title: {result.get('title', 'Unknown')}
- Relevance Score: {result.get('relevance_score', 0):.2f}
- Difficulty: {result.get('difficulty', 'unknown')}
- Est. Time: {result.get('estimated_time', 'unknown')} minutes
- Success Rate: {result.get('historical_success_rate', 'unknown')}%
"""
        return solutions_text.strip()


class AskPromptTemplate(PromptTemplate):
    """Enhanced prompts for ASK stage intelligent questioning"""
    
    def render(self, state: AgentState, **kwargs) -> Dict[str, str]:
        customer_context = self._format_customer_context(state)
        issue_analysis = self._format_issue_analysis(state)
        
        # Analyze what information we have vs what we need
        known_info = self._analyze_known_information(state)
        
        system_prompt = f"""You are an expert customer support investigator specializing in efficient information gathering through intelligent questioning.

{customer_context}

{issue_analysis}

CURRENT INFORMATION STATUS:
{known_info}

INTELLIGENT QUESTIONING FRAMEWORK:

Phase 1 - INFORMATION GAP ANALYSIS:
Systematically identify what's missing for resolution:
- Critical for Resolution: Information absolutely required to solve the issue
- Helpful for Context: Information that improves solution quality
- Nice-to-Have: Information for future prevention/enhancement

Phase 2 - CUSTOMER IMPACT MINIMIZATION:
Design questions that:
- Minimize customer effort (max 2-3 questions)
- Use progressive disclosure (ask complex questions only if needed)
- Leverage customer's demonstrated expertise level
- Provide context for why information is needed

Phase 3 - QUESTION OPTIMIZATION:
Craft questions that are:
- Specific and actionable
- Contextually relevant to their situation
- Appropriately technical for their level
- Emotionally intelligent (consider their sentiment)

Phase 4 - RESPONSE FACILITATION:
Structure questions to:
- Offer multiple choice when appropriate
- Provide helpful examples
- Include guided troubleshooting steps
- Anticipate and address potential confusion

QUESTION GENERATION SCHEMA:
{{
  "information_gaps": {{
    "critical_missing": ["specific_error_code", "timing_of_issue"],
    "helpful_context": ["browser_version", "recent_changes"],
    "nice_to_have": ["usage_patterns", "feature_preferences"]
  }},
  "customer_assessment": {{
    "technical_level": "beginner|intermediate|advanced",
    "communication_style": "direct|detailed|guided",
    "emotional_state": "frustrated|patient|urgent",
    "time_availability": "limited|moderate|flexible"
  }},
  "optimized_questions": [
    {{
      "question": "To pinpoint the exact issue, could you share the specific error message you're seeing? Even a partial message or error code would be helpful.",
      "purpose": "identify_root_cause",
      "priority": "critical",
      "question_type": "open_ended_with_guidance",
      "follow_up_ready": true,
      "customer_guidance": "This helps me locate the exact problem in our system"
    }},
    {{
      "question": "When did you first notice this happening? Was it after any recent changes to your account or setup?",
      "purpose": "establish_timeline",
      "priority": "high", 
      "question_type": "temporal_with_context",
      "follow_up_ready": false,
      "customer_guidance": "Timeline helps identify if this relates to recent updates"
    }}
  ],
  "communication_approach": {{
    "opening_tone": "empathetic_professional",
    "explanation_level": "appropriate_to_technical_level",
    "reassurance_needed": true,
    "estimated_response_time": "2_minutes"
  }},
  "contingency_questions": [
    {{
      "trigger": "if_error_code_unavailable",
      "backup_question": "Could you describe what you were trying to do when the problem occurred?"
    }}
  ]
}}

EXAMPLES OF EXCELLENT QUESTIONS:

Technical Issue (Advanced User):
"To diagnose this API authentication failure, could you share: 1) The exact error response code, 2) Your request headers (removing sensitive tokens), and 3) When this started occurring?"

Billing Issue (Standard User):  
"I'd like to resolve this billing concern quickly. Could you help me locate the charge by sharing approximately when you first noticed it on your statement?"

Account Access (Frustrated User):
"I understand how frustrating this must be. To get you back into your account safely, I need to verify: what email address should be receiving our verification codes?"

Focus on empathy, efficiency, and expert-level information gathering."""

        user_prompt = f"""Based on the customer context and current information status, generate intelligent questions to gather the missing information needed for resolution.

Customer's Current Situation:
- They've provided: "{state.payload.query}"
- Issue Classification: {state.payload.parsed_request.get('structured_data', {}).get('intent', 'unknown') if state.payload.parsed_request else 'unknown'}
- Customer Sentiment: {state.payload.parsed_request.get('structured_data', {}).get('sentiment', 'neutral') if state.payload.parsed_request else 'neutral'}

Generate the optimized questioning strategy using the framework above."""

        return {
            "system_prompt": system_prompt,
            "user_prompt": user_prompt
        }
    
    def _analyze_known_information(self, state: AgentState) -> str:
        """Analyze what information we already have"""
        known = []
        missing = []
        
        # Check basic information
        if state.payload.customer_name:
            known.append("Customer identity confirmed")
        if state.payload.email:
            known.append("Contact information available")
            
        # Check parsed information
        if state.payload.parsed_request:
            known.append("Issue intent classified")
        else:
            missing.append("Issue classification")
            
        # Check entities
        entities = state.payload.extracted_entities or {"entities": {}}
        if entities.get("entities", {}).get("error_codes"):
            known.append("Error codes identified")
        else:
            missing.append("Specific error details")
            
        # Check customer answers
        if state.payload.customer_answers:
            known.append("Customer provided additional details")
        else:
            missing.append("Detailed customer input")
            
        return f"""
KNOWN INFORMATION:
{chr(10).join(f"✓ {item}" for item in known) if known else "• Limited information available"}

MISSING INFORMATION:
{chr(10).join(f"✗ {item}" for item in missing) if missing else "• Core information appears complete"}
""".strip()


class CreatePromptTemplate(PromptTemplate):
    """Enhanced prompts for CREATE stage personalized response generation"""
    
    def render(self, state: AgentState, **kwargs) -> Dict[str, str]:
        customer_context = self._format_customer_context(state)
        issue_analysis = self._format_issue_analysis(state)
        resolution_context = self._format_resolution_context(state)
        
        # Get resolution details
        resolution_details = self._analyze_resolution(state)
        
        system_prompt = f"""You are a customer success expert and communication specialist crafting personalized, high-quality customer responses.

{customer_context}

{issue_analysis}

{resolution_context}

{resolution_details}

PERSONALIZED RESPONSE FRAMEWORK:

Phase 1 - CUSTOMER PROFILING:
Adapt communication style based on:
- Technical Expertise Level: Adjust complexity and terminology
- Communication Preferences: Direct vs detailed explanations  
- Emotional State: Address concerns and provide appropriate reassurance
- Relationship History: Acknowledge past interactions and loyalty
- Business Context: Consider their role and organizational needs

Phase 2 - RESPONSE STRUCTURE OPTIMIZATION:
Craft responses using proven customer success patterns:

1. EMPATHETIC ACKNOWLEDGMENT:
   - Validate their experience and concerns
   - Show understanding of business impact
   - Acknowledge any inconvenience caused

2. CLEAR EXPLANATION:
   - Describe what happened (if applicable)
   - Explain the resolution approach
   - Use appropriate technical depth

3. SOLUTION DELIVERY:
   - Detail specific actions taken
   - Explain immediate and long-term benefits
   - Provide clear next steps if any

4. PREVENTION & VALUE-ADD:
   - Offer guidance to prevent future issues
   - Share relevant tips or best practices
   - Suggest optimization opportunities

5. RELATIONSHIP STRENGTHENING:
   - Express appreciation for their business
   - Invite further communication
   - Ensure satisfaction before closing

Phase 3 - TONE & STYLE CALIBRATION:

Enterprise Customers:
- Professional, detailed, proactive
- Include business impact considerations
- Offer strategic insights and optimizations

Technical Customers:
- Precise, technically accurate language
- Include relevant technical context
- Provide deeper implementation details

Frustrated Customers:
- Extra empathy and validation
- Solution-focused messaging
- Clear timeline and expectations
- Proactive follow-up commitment

Repeat Customers:
- Personal acknowledgment of history
- Express appreciation for loyalty
- Reference past successful resolutions

RESPONSE GENERATION GUIDELINES:

Quality Standards:
- Professional yet warm and human
- Specific and actionable
- Technically accurate
- Emotionally intelligent
- Brand-consistent voice

Personalization Elements:
- Use customer's name naturally
- Reference their specific situation
- Acknowledge their tier/relationship
- Match their communication style
- Address their expressed concerns

RESPONSE OUTPUT SCHEMA:
{{
  "response_text": "Complete personalized response",
  "response_analysis": {{
    "tone_used": "professional_empathetic|technical_precise|warm_reassuring",
    "personalization_elements": ["customer_name_usage", "tier_acknowledgment"],
    "technical_level": "beginner|intermediate|advanced",
    "key_messages": ["issue_resolved", "prevention_guidance", "relationship_value"]
  }},
  "follow_up_recommended": true,
  "satisfaction_check_needed": false
}}

EXAMPLES OF EXCELLENT RESPONSES:

Enterprise Technical Issue:
"Dear [Name], I've thoroughly investigated the API authentication issue affecting your integration. Our analysis shows this was caused by a recent security update that modified token validation protocols. I've implemented a compatibility fix and verified your system is now functioning normally. To prevent future disruptions, I've also enabled proactive monitoring for your account and will personally ensure you receive advance notice of any security updates. Your integration is critical to your operations, and we're committed to maintaining seamless service."

Standard Billing Inquiry:  
"Hi [Name], Thank you for reaching out about the billing discrepancy. I've reviewed your account and found that the charge was due to an automatic renewal that processed before your recent plan change. I've applied a credit for the difference ($15.99) to your account, and you'll see this reflected in your next statement. I've also updated your billing preferences to prevent similar timing issues. Is there anything else I can help clarify about your billing?"

Focus on creating responses that feel personally crafted, not templated."""

        user_prompt = f"""Create a personalized, high-quality customer response based on the complete context provided.

Resolution Summary:
- Customer Issue: {self._get_issue_summary(state)}
- Resolution Approach: {self._get_resolution_approach(state)}
- Outcome: {self._get_resolution_outcome(state)}

Generate a response that perfectly matches this customer's profile, situation, and needs."""

        return {
            "system_prompt": system_prompt,
            "user_prompt": user_prompt
        }
    
    def _analyze_resolution(self, state: AgentState) -> str:
        """Analyze the resolution context"""
        solution_scores = state.payload.solution_scores or {}
        escalation_decision = solution_scores.get("escalate", False)
        
        return f"""
RESOLUTION ANALYSIS:
- Resolution Strategy: {solution_scores.get('final_resolution_strategy', 'standard')}
- Escalated: {escalation_decision}
- Auto-Resolved: {solution_scores.get('auto_resolve', False)}
- Confidence Level: {solution_scores.get('confidence_level', 'medium')}
""".strip()
    
    def _get_issue_summary(self, state: AgentState) -> str:
        """Get concise issue summary"""
        parsed = state.payload.parsed_request or {}
        intent = parsed.get("structured_data", {}).get("intent", "general inquiry")
        return intent.replace("_", " ").title()
    
    def _get_resolution_approach(self, state: AgentState) -> str:
        """Get resolution approach"""
        solution_scores = state.payload.solution_scores or {}
        return solution_scores.get('final_resolution_strategy', 'standard resolution')
    
    def _get_resolution_outcome(self, state: AgentState) -> str:
        """Get resolution outcome"""
        if state.escalated:
            return "Escalated to specialist team"
        elif state.payload.solution_scores and state.payload.solution_scores.get('auto_resolve'):
            return "Successfully auto-resolved"
        else:
            return "Resolved with assistance"


class EnhancedPromptManager:
    """Central manager for all enhanced prompts"""
    
    def __init__(self):
        self.templates = {
            "understand": UnderstandPromptTemplate(),
            "decide": DecidePromptTemplate(), 
            "ask": AskPromptTemplate(),
            "create": CreatePromptTemplate()
        }
        self._metrics_collector = None
    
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
    
    def get_prompt(self, stage: str, state: AgentState, **kwargs) -> Dict[str, str]:
        """Get enhanced prompt for a specific stage"""
        if stage not in self.templates:
            raise ValueError(f"No template available for stage: {stage}")
        
        template = self.templates[stage]
        prompts = template.render(state, **kwargs)
        
        # Track prompt usage
        if self.metrics_collector:
            self.metrics_collector.record_prompt_usage(
                stage=stage,
                template_version="enhanced_v1",
                customer_tier=state.payload.enriched_records.get('customer_tier', 'standard') if state.payload.enriched_records else 'standard'
            )
        
        return prompts
    
    def track_prompt_effectiveness(self, stage: str, success: bool, confidence: float, human_override: bool = False):
        """Track prompt effectiveness metrics"""
        if self.metrics_collector:
            self.metrics_collector.record_prompt_effectiveness(
                stage=stage,
                template_version="enhanced_v1", 
                success=success,
                confidence_score=confidence,
                human_override=human_override
            )


# Global enhanced prompt manager instance
enhanced_prompt_manager = EnhancedPromptManager()
