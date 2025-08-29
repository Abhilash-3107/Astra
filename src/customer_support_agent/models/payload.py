"""
Customer payload data models
"""

from enum import Enum
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field
from datetime import datetime


class TicketPriority(str, Enum):
    """Ticket priority levels"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class CustomerPayload(BaseModel):
    """Main customer support payload that flows through all stages"""
    
    # Required input fields
    customer_name: str = Field(description="Customer's full name")
    email: str = Field(description="Customer's email address")
    query: str = Field(description="Customer's support request")
    priority: TicketPriority = Field(description="Ticket priority level")
    ticket_id: str = Field(description="Unique ticket identifier")
    
    # Timestamps
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    # Stage-specific data (populated as agent progresses)
    parsed_request: Optional[Dict[str, Any]] = None
    extracted_entities: Optional[Dict[str, Any]] = None
    normalized_fields: Optional[Dict[str, Any]] = None
    enriched_records: Optional[Dict[str, Any]] = None
    flags_calculations: Optional[Dict[str, Any]] = None
    clarification_questions: Optional[List[str]] = None
    customer_answers: Optional[Dict[str, Any]] = None
    knowledge_base_results: Optional[List[Dict[str, Any]]] = None
    solution_scores: Optional[Dict[str, Any]] = None
    escalation_decision: Optional[bool] = None
    ticket_updates: Optional[Dict[str, Any]] = None
    generated_response: Optional[str] = None
    api_call_results: Optional[List[Dict[str, Any]]] = None
    notification_results: Optional[List[Dict[str, Any]]] = None
    
    # Metadata
    stage_history: List[str] = Field(default_factory=list)
    processing_notes: List[str] = Field(default_factory=list)
    audit_trail: List[Dict[str, Any]] = Field(default_factory=list)
    
    def add_stage_note(self, stage: str, note: str) -> None:
        """Add a processing note for a specific stage"""
        self.processing_notes.append(f"[{stage}] {note}")
        self.updated_at = datetime.utcnow()
    
    def mark_stage_complete(self, stage: str) -> None:
        """Mark a stage as completed"""
        if stage not in self.stage_history:
            self.stage_history.append(stage)
        self.updated_at = datetime.utcnow()
