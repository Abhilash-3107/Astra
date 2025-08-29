"""
Configuration loading utilities
"""

import yaml
from pathlib import Path
from typing import Dict, Any

from ..models.config import AgentConfig, StageConfig, AbilityConfig, MCPServerType, StageMode


def load_agent_config(config_path: str) -> AgentConfig:
    """Load agent configuration from YAML file"""
    
    config_file = Path(config_path)
    if not config_file.exists():
        raise FileNotFoundError(f"Configuration file not found: {config_path}")
    
    with open(config_file, 'r') as f:
        config_data = yaml.safe_load(f)
    
    # Convert stages data to StageConfig objects
    stages = []
    for stage_data in config_data.get('stages', []):
        abilities = []
        for ability_data in stage_data.get('abilities', []):
            ability_config = AbilityConfig(
                name=ability_data['name'],
                server_type=MCPServerType(ability_data['server_type']),
                timeout_seconds=ability_data.get('timeout_seconds', 30),
                required=ability_data.get('required', True),
                parameters=ability_data.get('parameters', {})
            )
            abilities.append(ability_config)
        
        stage_config = StageConfig(
            name=stage_data['name'],
            mode=StageMode(stage_data['mode']),
            abilities=abilities,
            depends_on=stage_data.get('depends_on', []),
            timeout_seconds=stage_data.get('timeout_seconds', 60),
            max_retries=stage_data.get('max_retries', 3),
            skip_on_error=stage_data.get('skip_on_error', False),
            description=stage_data.get('description', '')
        )
        stages.append(stage_config)
    
    # Create AgentConfig
    agent_config = AgentConfig(
        name=config_data.get('name', 'Customer Support Agent'),
        version=config_data.get('version', '1.0.0'),
        description=config_data.get('description', ''),
        stages=stages,
        mcp_servers=config_data.get('mcp_servers', {}),
        global_timeout_seconds=config_data.get('global_timeout_seconds', 300),
        max_concurrent_stages=config_data.get('max_concurrent_stages', 1),
        enable_state_persistence=config_data.get('enable_state_persistence', True),
        debug_mode=config_data.get('debug_mode', False)
    )
    
    return agent_config
