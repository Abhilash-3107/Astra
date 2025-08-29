"""
Routes abilities to appropriate MCP servers
"""

from typing import Dict, Any, Optional
from ..models.config import MCPServerType, AbilityConfig
from .client import MCPClient
from .mock_servers import MockAtlasServer, MockCommonServer, MockStateServer


class AbilityRouter:
    """Routes ability execution requests to appropriate servers"""
    
    def __init__(self, use_mock_servers: bool = True):
        self.use_mock_servers = use_mock_servers
        self.clients: Dict[MCPServerType, Optional[MCPClient]] = {
            MCPServerType.ATLAS: None,
            MCPServerType.COMMON: None,
            MCPServerType.STATE: None
        }
    
    def set_client(self, server_type: MCPServerType, client: MCPClient) -> None:
        """Set MCP client for a server type"""
        self.clients[server_type] = client
    
    async def execute_ability(self, ability_config: AbilityConfig, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Execute an ability using the appropriate server"""
        
        if self.use_mock_servers:
            return await self._execute_mock_ability(ability_config, parameters)
        else:
            return await self._execute_real_ability(ability_config, parameters)
    
    async def _execute_mock_ability(self, ability_config: AbilityConfig, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Execute ability using mock servers"""
        
        if ability_config.server_type == MCPServerType.ATLAS:
            result = await MockAtlasServer.execute_ability(ability_config.name, parameters)
        elif ability_config.server_type == MCPServerType.COMMON:
            result = await MockCommonServer.execute_ability(ability_config.name, parameters)
        elif ability_config.server_type == MCPServerType.STATE:
            result = await MockStateServer.execute_ability(ability_config.name, parameters)
        else:
            return {
                "success": False,
                "error": f"Unknown server type: {ability_config.server_type}"
            }
        
        return {
            "success": True,
            "result": result,
            "server_type": ability_config.server_type.value,
            "ability": ability_config.name,
            "mock": True
        }
    
    async def _execute_real_ability(self, ability_config: AbilityConfig, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Execute ability using real MCP clients"""
        
        client = self.clients.get(ability_config.server_type)
        if not client:
            return {
                "success": False,
                "error": f"No client configured for server type: {ability_config.server_type}"
            }
        
        return await client.execute_ability(ability_config.name, parameters)
    
    async def health_check_all(self) -> Dict[str, bool]:
        """Check health of all configured servers"""
        health_status = {}
        
        if self.use_mock_servers:
            health_status[MCPServerType.ATLAS.value] = True
            health_status[MCPServerType.COMMON.value] = True
            health_status[MCPServerType.STATE.value] = True
        else:
            for server_type, client in self.clients.items():
                if client:
                    health_status[server_type.value] = await client.health_check()
                else:
                    health_status[server_type.value] = False
        
        return health_status
