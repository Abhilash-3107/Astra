"""
Agent state management models
"""

from typing import Dict, Any, Optional, List, Union
from pydantic import BaseModel, Field, field_validator
from datetime import datetime
from enum import Enum

from .payload import CustomerPayload


class StageMode(str, Enum):
    """Stage execution modes"""
    DETERMINISTIC = "deterministic"
    NON_DETERMINISTIC = "non_deterministic"
    HUMAN_INTERACTION = "human_interaction"


class StageStatus(str, Enum):
    """Stage execution status"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


class StageResult(BaseModel):
    """Result of a stage execution"""
    stage_name: str
    status: StageStatus
    started_at: datetime
    completed_at: Optional[datetime] = None
    execution_time_ms: Optional[int] = None
    abilities_executed: List[str] = Field(default_factory=list)
    mcp_calls: List[Dict[str, Any]] = Field(default_factory=list)
    error_message: Optional[str] = None
    output_data: Optional[Dict[str, Any]] = None


class ExecutionContext(BaseModel):
    """Context for stage execution"""
    session_id: str
    current_stage: str
    execution_mode: StageMode
    retry_count: int = 0
    max_retries: int = 3
    timeout_seconds: int = 30
    debug_mode: bool = False


class AgentState(BaseModel):
    """Complete state of the Lang Graph Agent"""
    
    # Core payload
    payload: CustomerPayload
    
    @field_validator('payload', mode='before')
    @classmethod
    def validate_payload(cls, v):
        """Validate and convert payload to CustomerPayload if needed"""
        if isinstance(v, CustomerPayload):
            return v
        elif isinstance(v, dict):
            return CustomerPayload(**v)
        else:
            raise ValueError(f"payload must be CustomerPayload or dict, got {type(v)}")
    
    # Execution context
    context: ExecutionContext
    
    # Stage tracking
    current_stage_index: int = 0
    stage_results: List[StageResult] = Field(default_factory=list)
    
    # Workflow control
    is_complete: bool = False
    requires_human_input: bool = False
    escalated: bool = False
    
    # Timestamps
    workflow_started_at: datetime = Field(default_factory=datetime.utcnow)
    workflow_completed_at: Optional[datetime] = None
    
    # Error handling
    last_error: Optional[str] = None
    error_count: int = 0
    
    def get_current_stage_result(self) -> Optional[StageResult]:
        """Get the result of the current stage"""
        if self.stage_results and self.current_stage_index < len(self.stage_results):
            return self.stage_results[self.current_stage_index]
        return None
    
    def add_stage_result(self, result: StageResult) -> None:
        """Add a stage execution result"""
        self.stage_results.append(result)
        if result.status == StageStatus.COMPLETED:
            self.payload.mark_stage_complete(result.stage_name)
    
    def mark_complete(self) -> None:
        """Mark the entire workflow as complete"""
        self.is_complete = True
        self.workflow_completed_at = datetime.utcnow()
    
    def record_error(self, error_message: str) -> None:
        """Record an error in the workflow"""
        self.last_error = error_message
        self.error_count += 1
