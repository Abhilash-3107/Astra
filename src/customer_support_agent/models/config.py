"""
Configuration models for stages and agent
"""

from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field
from enum import Enum

from .state import StageMode


class MCPServerType(str, Enum):
    """MCP Server types"""
    ATLAS = "atlas"
    COMMON = "common"
    STATE = "state"


class AbilityConfig(BaseModel):
    """Configuration for an individual ability"""
    name: str
    server_type: MCPServerType
    timeout_seconds: int = 30
    required: bool = True
    parameters: Dict[str, Any] = Field(default_factory=dict)


class StageConfig(BaseModel):
    """Configuration for a workflow stage"""
    name: str
    mode: StageMode
    abilities: List[AbilityConfig]
    depends_on: List[str] = Field(default_factory=list)
    timeout_seconds: int = 60
    max_retries: int = 3
    skip_on_error: bool = False
    description: str = ""


class AgentConfig(BaseModel):
    """Complete agent configuration"""
    name: str = "Langie Customer Support Agent"
    version: str = "1.0.0"
    description: str = "Lang Graph Agent for Customer Support Workflows"
    
    # Stage definitions
    stages: List[StageConfig]
    
    # MCP Server configurations
    mcp_servers: Dict[str, Dict[str, Any]] = Field(default_factory=dict)
    
    # Global settings
    global_timeout_seconds: int = 300
    max_concurrent_stages: int = 1
    enable_state_persistence: bool = True
    debug_mode: bool = False
    
    def get_stage_by_name(self, name: str) -> Optional[StageConfig]:
        """Get stage configuration by name"""
        for stage in self.stages:
            if stage.name == name:
                return stage
        return None
    
    def get_stage_names(self) -> List[str]:
        """Get list of all stage names in order"""
        return [stage.name for stage in self.stages]
