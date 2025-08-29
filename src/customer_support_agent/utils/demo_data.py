"""
Demo data for testing the agent
"""

from ..models.payload import CustomerPayload, TicketPriority


def create_sample_payload() -> CustomerPayload:
    """Create a sample customer payload for testing"""
    
    return CustomerPayload(
        customer_name="John Smith",
        email="john.smith@email.com",
        query="I was charged $99.99 for Premium Support but I want to cancel my subscription. Can you help me get a refund?",
        priority=TicketPriority.MEDIUM,
        ticket_id="TKT-2024-001"
    )


def create_complex_payload() -> CustomerPayload:
    """Create a more complex customer payload"""
    
    return CustomerPayload(
        customer_name="Sarah Johnson",
        email="sarah.j@company.com",
        query="Our API integration stopped working yesterday and we're losing orders. This is critical for our business. Error code: API_500_TIMEOUT. We're on the Enterprise plan.",
        priority=TicketPriority.CRITICAL,
        ticket_id="TKT-2024-002"
    )


def create_simple_payload() -> CustomerPayload:
    """Create a simple customer payload"""
    
    return CustomerPayload(
        customer_name="Mike Davis",
        email="mike.d@gmail.com", 
        query="How do I reset my password?",
        priority=TicketPriority.LOW,
        ticket_id="TKT-2024-003"
    )
