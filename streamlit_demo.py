#!/usr/bin/env python3
"""
Streamlit Demo UI for Customer Support Agent
Interactive showcase of the enhanced prompting system
"""

import streamlit as st
import asyncio
import time
import json
from datetime import datetime
from typing import Dict, Any, List

# Configure Streamlit page
st.set_page_config(
    page_title="Customer Support Agent Demo",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Import our agent system
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from src.customer_support_agent.core.agent import CustomerSupportAgent
from src.customer_support_agent.utils.config_loader import load_agent_config
from src.customer_support_agent.models.payload import CustomerPayload, TicketPriority


@st.cache_resource
def initialize_agent():
    """Initialize the customer support agent (cached for performance)"""
    config = load_agent_config("config/agent_config.yaml")
    agent = CustomerSupportAgent(config, use_mock_servers=True)
    return agent


def get_demo_scenarios() -> List[Dict[str, Any]]:
    """Get the 8 enterprise demo scenarios"""
    return [
        {
            "id": "CRIT-2024-001",
            "customer_name": "Sarah Johnson",
            "email": "s.johnson@techcorp.com",
            "query": "Our entire development team can't access the API since this morning. We have a critical release today!",
            "priority": TicketPriority.CRITICAL,
            "category": "Technical Issue",
            "urgency": "🔴 Critical",
            "description": "API access failure affecting entire development team with critical release deadline"
        },
        {
            "id": "BILL-2024-089",
            "customer_name": "Mike Chen",
            "email": "m.chen@startup.io",
            "query": "Billing discrepancy - charged $2,500 instead of $250 for our monthly subscription",
            "priority": TicketPriority.HIGH,
            "category": "Billing",
            "urgency": "🟠 High",
            "description": "Significant billing error with 10x overcharge on monthly subscription"
        },
        {
            "id": "INFO-2024-203",
            "customer_name": "Emma Rodriguez",
            "email": "emma.r@smallbiz.com",
            "query": "How do I set up automated backups for my data? First time user here.",
            "priority": TicketPriority.LOW,
            "category": "Information",
            "urgency": "🟢 Low",
            "description": "New user requesting guidance on automated backup configuration"
        },
        {
            "id": "TECH-2024-156",
            "customer_name": "David Kim",
            "email": "d.kim@enterprise.corp",
            "query": "Integration with our SSO system is failing with error code 500. Need immediate assistance.",
            "priority": TicketPriority.HIGH,
            "category": "Integration",
            "urgency": "🟠 High",
            "description": "SSO integration failure affecting enterprise customer access"
        },
        {
            "id": "COMP-2024-078",
            "customer_name": "Lisa Wang",
            "email": "lisa@healthcare.org",
            "query": "Data privacy question - where is patient data stored and is it HIPAA compliant?",
            "priority": TicketPriority.MEDIUM,
            "category": "Compliance",
            "urgency": "🟡 Medium",
            "description": "Healthcare customer asking about HIPAA compliance and data storage"
        },
        {
            "id": "AUTH-2024-134",
            "customer_name": "Alex Thompson",
            "email": "alex.t@retailchain.com",
            "query": "Account locked after password reset. Can't access dashboard for past 2 hours.",
            "priority": TicketPriority.MEDIUM,
            "category": "Authentication",
            "urgency": "🟡 Medium",
            "description": "Account lockout issue preventing dashboard access after password reset"
        },
        {
            "id": "REFUND-2024-045",
            "customer_name": "Rachel Green",
            "email": "r.green@nonprofit.org",
            "query": "Requesting refund for unused subscription. Organization closed due to funding.",
            "priority": TicketPriority.LOW,
            "category": "Refund",
            "urgency": "🟢 Low",
            "description": "Nonprofit organization requesting refund due to closure"
        },
        {
            "id": "PERF-2024-089",
            "customer_name": "Tom Miller",
            "email": "t.miller@logistics.com",
            "query": "Performance issues with real-time tracking. System timeout after 30 seconds.",
            "priority": TicketPriority.HIGH,
            "category": "Performance",
            "urgency": "🟠 High",
            "description": "Performance degradation affecting real-time tracking functionality"
        }
    ]


async def process_ticket_async(agent, payload):
    """Process a ticket asynchronously"""
    return await agent.run(payload)


def run_async_in_streamlit(coro):
    """Helper to run async code in Streamlit"""
    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    
    return loop.run_until_complete(coro)


def display_stage_progress(result):
    """Display detailed stage-by-stage progress with input/output"""
    st.subheader("🔄 Detailed Workflow Progress")
    st.markdown("*Click on any stage to see detailed input/output data*")
    
    # Group stages for better layout
    stage_groups = [
        ("📥 Intake & Analysis", ["INTAKE", "UNDERSTAND", "PREPARE"]),
        ("🤔 Decision & Interaction", ["ASK", "WAIT", "RETRIEVE", "DECIDE"]),
        ("✨ Response Generation", ["UPDATE", "CREATE", "DO", "COMPLETE"])
    ]
    
    for group_name, group_stages in stage_groups:
        st.markdown(f"**{group_name}**")
        
        for stage_result in result.stage_results:
            if stage_result.stage_name in group_stages:
                
                # Status indicator
                if stage_result.status.value == "completed":
                    status_icon = "✅"
                    status_color = "success"
                elif stage_result.status.value == "failed":
                    status_icon = "❌"
                    status_color = "error"
                else:
                    status_icon = "⚠️"
                    status_color = "warning"
                
                # Create expandable section for each stage
                with st.expander(f"{status_icon} **{stage_result.stage_name}** - {stage_result.execution_time_ms}ms", expanded=False):
                    
                    # Stage overview
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.metric("Status", stage_result.status.value.upper())
                    with col2:
                        st.metric("Execution Time", f"{stage_result.execution_time_ms}ms")
                    with col3:
                        # Find stage position in the workflow
                        stage_position = next((i for i, sr in enumerate(result.stage_results) if sr.stage_name == stage_result.stage_name), 0) + 1
                        st.metric("Stage Position", f"{stage_position}/11")
                    
                    st.markdown("---")
                    
                    # Input/Output tabs
                    input_tab, output_tab, context_tab = st.tabs(["📥 Input", "📤 Output", "🔍 Context"])
                    
                    with input_tab:
                        st.markdown("**Stage Input Data:**")
                        display_stage_input(stage_result, result)
                    
                    with output_tab:
                        st.markdown("**Stage Output Data:**")
                        display_stage_output(stage_result, result)
                    
                    with context_tab:
                        st.markdown("**Execution Context:**")
                        if stage_result.error_message:
                            st.error(f"Error: {stage_result.error_message}")
                        
                        # Show available context data
                        context_data = {
                            "abilities_executed": stage_result.abilities_executed,
                            "mcp_calls": len(stage_result.mcp_calls),
                            "started_at": stage_result.started_at.isoformat(),
                            "completed_at": stage_result.completed_at.isoformat() if stage_result.completed_at else None
                        }
                        
                        if stage_result.output_data:
                            context_data["output_data"] = stage_result.output_data
                            
                        st.json(context_data)
        
        st.markdown("")  # Add spacing between groups


def display_stage_input(stage_result, result):
    """Display input data for a specific stage"""
    stage_name = stage_result.stage_name
    
    if stage_name == "INTAKE":
        st.markdown("**Customer Payload:**")
        st.json({
            "customer_name": result.payload.customer_name,
            "email": result.payload.email,
            "query": result.payload.query,
            "priority": result.payload.priority,
            "ticket_id": result.payload.ticket_id
        })
    
    elif stage_name == "UNDERSTAND":
        st.markdown("**Customer Query:**")
        st.text_area("Query Text", result.payload.query, height=100, disabled=True)
        st.markdown("**Customer Context:**")
        st.json({
            "customer_name": result.payload.customer_name,
            "email": result.payload.email,
            "priority": result.payload.priority
        })
    
    elif stage_name == "PREPARE":
        st.markdown("**Parsed Request Data:**")
        if result.payload.parsed_request:
            st.json(result.payload.parsed_request)
        else:
            st.info("No parsed request data available")
    
    elif stage_name == "ASK":
        st.markdown("**Current Understanding:**")
        if result.payload.parsed_request:
            st.json(result.payload.parsed_request.get('structured_data', {}))
        st.markdown("**Context for Question Generation:**")
        st.json({
            "customer": result.payload.customer_name,
            "priority": result.payload.priority,
            "complexity": result.payload.flags_calculations.get('flags', {}).get('complexity_score', 'N/A') if result.payload.flags_calculations else 'N/A'
        })
    
    elif stage_name == "WAIT":
        st.markdown("**Questions to Customer:**")
        if result.payload.clarification_questions:
            for i, q in enumerate(result.payload.clarification_questions, 1):
                st.markdown(f"{i}. {q}")
        else:
            st.info("No clarification questions generated")
    
    elif stage_name == "RETRIEVE":
        st.markdown("**Search Parameters:**")
        if result.payload.parsed_request:
            search_terms = result.payload.parsed_request.get('structured_data', {}).get('entities', [])
            st.json({"search_terms": search_terms, "intent": result.payload.parsed_request.get('structured_data', {}).get('intent', 'Unknown')})
        else:
            st.info("No search parameters available")
    
    elif stage_name == "DECIDE":
        st.markdown("**Knowledge Base Results:**")
        if result.payload.knowledge_base_results:
            st.write(f"Found {len(result.payload.knowledge_base_results)} articles")
            for article in result.payload.knowledge_base_results[:3]:  # Show first 3
                st.json(article)
        else:
            st.info("No knowledge base results")
    
    elif stage_name == "UPDATE":
        st.markdown("**Decision Results:**")
        if result.payload.solution_scores:
            st.json(result.payload.solution_scores)
        else:
            st.info("No decision results available")
    
    elif stage_name == "CREATE":
        st.markdown("**Response Generation Context:**")
        st.json({
            "customer": result.payload.customer_name,
            "intent": result.payload.parsed_request.get('structured_data', {}).get('intent', 'Unknown') if result.payload.parsed_request else 'Unknown',
            "decision_made": bool(result.payload.solution_scores),
            "kb_articles": len(result.payload.knowledge_base_results) if result.payload.knowledge_base_results else 0
        })
    
    elif stage_name == "DO":
        st.markdown("**Execution Parameters:**")
        if result.payload.api_call_results or result.payload.notification_results:
            st.json({
                "api_calls_to_execute": len(result.payload.api_call_results) if result.payload.api_call_results else 0,
                "notifications_to_send": len(result.payload.notification_results) if result.payload.notification_results else 0
            })
        else:
            st.info("No execution parameters available")
    
    elif stage_name == "COMPLETE":
        st.markdown("**Final State:**")
        st.json({
            "total_stages": len(result.stage_results),
            "errors": result.error_count,
            "completion_status": result.is_complete
        })
    
    else:
        st.info(f"No specific input display configured for {stage_name}")


def display_stage_output(stage_result, result):
    """Display output data for a specific stage"""
    stage_name = stage_result.stage_name
    
    if stage_name == "INTAKE":
        st.markdown("**Validated Payload:**")
        st.success("✅ Payload successfully validated and ingested")
        st.json({
            "validation_status": "passed",
            "required_fields": ["customer_name", "email", "query", "priority", "ticket_id"],
            "optional_fields_present": []
        })
    
    elif stage_name == "UNDERSTAND":
        st.markdown("**Parsed Request:**")
        if result.payload.parsed_request:
            st.json(result.payload.parsed_request)
        else:
            st.warning("No parsed request generated")
        
        st.markdown("**Extracted Entities:**")
        if result.payload.extracted_entities:
            st.json(result.payload.extracted_entities)
        else:
            st.info("No entities extracted")
    
    elif stage_name == "PREPARE":
        st.markdown("**Flags & Calculations:**")
        if result.payload.flags_calculations:
            st.json(result.payload.flags_calculations)
        else:
            st.info("No flags calculated")
    
    elif stage_name == "ASK":
        st.markdown("**Generated Questions:**")
        if result.payload.clarification_questions:
            for i, question in enumerate(result.payload.clarification_questions, 1):
                st.markdown(f"**Q{i}:** {question}")
        else:
            st.success("✅ No clarification needed - query is clear")
    
    elif stage_name == "WAIT":
        st.markdown("**Wait Status:**")
        st.success("✅ Mock responses received (simulated customer input)")
        st.info("In real implementation, this would wait for actual customer responses")
    
    elif stage_name == "RETRIEVE":
        st.markdown("**Knowledge Base Results:**")
        if result.payload.knowledge_base_results:
            st.success(f"✅ Found {len(result.payload.knowledge_base_results)} relevant articles")
            for i, article in enumerate(result.payload.knowledge_base_results, 1):
                with st.expander(f"Article {i}: {article.get('title', 'Untitled')}"):
                    st.json(article)
        else:
            st.warning("No knowledge base articles found")
    
    elif stage_name == "DECIDE":
        st.markdown("**Decision Results:**")
        if result.payload.solution_scores:
            st.json(result.payload.solution_scores)
        else:
            st.warning("No decision results generated")
    
    elif stage_name == "UPDATE":
        st.markdown("**State Updates:**")
        st.success("✅ Agent state updated with decision results")
        st.json({
            "decision_applied": bool(result.payload.solution_scores),
            "knowledge_integrated": bool(result.payload.knowledge_base_results),
            "ready_for_response": True
        })
    
    elif stage_name == "CREATE":
        st.markdown("**Generated Response:**")
        if result.payload.generated_response:
            st.text_area("Customer Response", result.payload.generated_response, height=150, disabled=True)
        else:
            st.warning("No customer response generated")
    
    elif stage_name == "DO":
        st.markdown("**Execution Results:**")
        
        if result.payload.api_call_results:
            st.markdown("**API Calls:**")
            for i, api_result in enumerate(result.payload.api_call_results, 1):
                with st.expander(f"API Call {i}"):
                    st.json(api_result)
        
        if result.payload.notification_results:
            st.markdown("**Notifications:**")
            for i, notification in enumerate(result.payload.notification_results, 1):
                with st.expander(f"Notification {i}"):
                    st.json(notification)
        
        if not result.payload.api_call_results and not result.payload.notification_results:
            st.info("No API calls or notifications executed")
    
    elif stage_name == "COMPLETE":
        st.markdown("**Completion Summary:**")
        st.success("✅ Workflow completed successfully")
        st.json({
            "final_payload_ready": True,
            "customer_response_generated": bool(result.payload.generated_response),
            "total_processing_time": f"{sum(sr.execution_time_ms for sr in result.stage_results)}ms",
            "success_rate": "100%" if result.error_count == 0 else f"{((len(result.stage_results) - result.error_count) / len(result.stage_results) * 100):.1f}%"
        })
    
    else:
        st.info(f"No specific output display configured for {stage_name}")


def display_ai_insights(result):
    """Display AI-powered insights"""
    st.subheader("🤖 AI Insights")
    
    # Extract insights from the result
    insights_col1, insights_col2 = st.columns(2)
    
    with insights_col1:
        st.metric("Intent Detected", 
                 result.payload.parsed_request.get('structured_data', {}).get('intent', 'Unknown') if result.payload.parsed_request else 'Unknown')
        
        st.metric("Complexity Score", 
                 result.payload.flags_calculations.get('flags', {}).get('complexity_score', 'N/A') if result.payload.flags_calculations else 'N/A')
    
    with insights_col2:
        st.metric("Questions Generated", 
                 len(result.payload.clarification_questions) if result.payload.clarification_questions else 0)
        
        st.metric("KB Articles Found", 
                 len(result.payload.knowledge_base_results) if result.payload.knowledge_base_results else 0)


def display_resolution_details(result):
    """Display resolution details"""
    st.subheader("📋 Resolution Details")
    
    if result.payload.generated_response:
        st.success("✅ **AI-Generated Response:**")
        st.write(result.payload.generated_response)
    
    if result.payload.clarification_questions:
        st.info("❓ **Clarification Questions Generated:**")
        for i, question in enumerate(result.payload.clarification_questions, 1):
            st.write(f"{i}. {question}")
    
    if result.payload.knowledge_base_results:
        st.info("📚 **Knowledge Base Articles:**")
        for article in result.payload.knowledge_base_results:
            with st.expander(f"📄 {article.get('title', 'Article')} (Relevance: {article.get('relevance_score', 0):.2f})"):
                st.write(f"**Difficulty:** {article.get('difficulty', 'N/A')}")
                st.write(f"**Estimated Time:** {article.get('estimated_time', 'N/A')} minutes")
                st.write(f"**Type:** {article.get('solution_type', 'N/A')}")


def main():
    """Main Streamlit app"""
    
    # Header
    st.title("🤖 Customer Support Agent Demo")
    st.markdown("### Enterprise-Grade AI-Powered Customer Support with Enhanced Prompting")
    
    # Sidebar
    st.sidebar.title("🎯 Demo Controls")
    st.sidebar.markdown("---")
    
    # Initialize agent
    with st.spinner("Initializing AI Agent..."):
        agent = initialize_agent()
    
    st.sidebar.success("✅ Agent Ready")
    st.sidebar.markdown(f"**Stages:** 11 AI-powered stages")
    st.sidebar.markdown(f"**Enhanced Prompts:** Context-aware decisions")
    
    # Demo scenarios
    scenarios = get_demo_scenarios()
    
    # Scenario selection
    st.sidebar.subheader("📋 Select Demo Scenario")
    scenario_options = [f"{s['id']} - {s['customer_name']} ({s['priority'].upper()}) - {s['category']}" for s in scenarios]
    selected_idx = st.sidebar.selectbox("Choose a ticket:", range(len(scenario_options)), 
                                       format_func=lambda x: scenario_options[x])
    
    selected_scenario = scenarios[selected_idx]
    
    # Display selected scenario as a ticket
    st.markdown("---")
    
    # Ticket header with priority indicator
    priority_icons = {
        "critical": "🔴",
        "high": "🟠", 
        "medium": "🟡",
        "low": "🟢"
    }
    priority_icon = priority_icons.get(selected_scenario['priority'], "⚪")
    
    # Compact ticket display using Streamlit components
    with st.expander(f"🎫 **Ticket #{selected_scenario['id']}** - {priority_icon} {selected_scenario['priority'].upper()} Priority", expanded=True):
        # Two-column layout for compact display
        col1, col2 = st.columns([3, 2])
        
        with col1:
            st.markdown(f"**👤 Customer:** {selected_scenario['customer_name']}")
            st.markdown(f"**📧 Email:** {selected_scenario['email']}")
            st.markdown(f"**📂 Category:** {selected_scenario['category']}")
            
        with col2:
            st.markdown(f"**🆔 Ticket ID:** {selected_scenario['id']}")
            st.markdown(f"**⏰ Status:** 🔄 Pending")
            st.markdown(f"**🤖 Assigned:** AI Agent")
        
        # Customer query section
        st.markdown("**💬 Customer Query:**")
        st.info(selected_scenario['query'])
        if selected_scenario['description']:
            st.caption(f"ℹ️ {selected_scenario['description']}")
    
    # Process button
    st.markdown("---")
    
    if st.button("🚀 Process Ticket with AI Agent", type="primary", use_container_width=True):
        
        # Create payload
        payload = CustomerPayload(
            customer_name=selected_scenario['customer_name'],
            email=selected_scenario['email'],
            query=selected_scenario['query'],
            priority=selected_scenario['priority'],
            ticket_id=selected_scenario['id']
        )
        
        # Processing animation
        progress_bar = st.progress(0)
        status_text = st.empty()
        start_time = time.time()
        
        with st.spinner("🤖 AI Agent processing ticket..."):
            # Run the agent
            result = run_async_in_streamlit(process_ticket_async(agent, payload))
            
            # Update progress
            for i in range(100):
                progress_bar.progress(i + 1)
                time.sleep(0.01)
        
        processing_time = time.time() - start_time
        
        # Results
        st.markdown("---")
        st.header("📊 Processing Results")
        
        # Success metrics
        success_col1, success_col2, success_col3, success_col4 = st.columns(4)
        
        with success_col1:
            if result.is_complete and result.error_count == 0:
                st.metric("Status", "✅ RESOLVED", delta="Success")
            else:
                st.metric("Status", "⚠️ INCOMPLETE", delta="Needs attention")
        
        with success_col2:
            st.metric("Processing Time", f"{processing_time:.1f}s")
        
        with success_col3:
            st.metric("Stages Completed", f"{len(result.stage_results)}/11")
        
        with success_col4:
            st.metric("Error Count", result.error_count)
        
        # Display detailed results
        if result.is_complete and result.error_count == 0:
            st.success("🎉 **Ticket Successfully Resolved by AI Agent!**")
            
            # Stage progress
            display_stage_progress(result)
            
            # AI insights
            display_ai_insights(result)
            
            # Resolution details
            display_resolution_details(result)
            
        else:
            st.warning("⚠️ **Ticket processing completed with issues**")
            display_stage_progress(result)
            
            if result.error_count > 0:
                st.error(f"❌ {result.error_count} error(s) encountered during processing")
        
        # Processing notes
        if result.payload.processing_notes:
            st.subheader("📝 Processing Notes")
            with st.expander("View detailed processing log"):
                for note in result.payload.processing_notes:
                    st.text(note) 


if __name__ == "__main__":
    main()
