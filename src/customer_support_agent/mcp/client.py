"""
MCP Client for communicating with Atlas and Common servers
"""

import asyncio
import aiohttp
from typing import Dict, Any, Optional
from datetime import datetime

from ..models.config import MCPServerType


class MCPClient:
    """Base MCP client for server communication"""
    
    def __init__(self, server_url: str, server_type: MCPServerType, timeout: int = 30):
        self.server_url = server_url
        self.server_type = server_type
        self.timeout = timeout
        self.session: Optional[aiohttp.ClientSession] = None
    
    async def __aenter__(self):
        """Async context manager entry"""
        self.session = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=self.timeout))
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        if self.session:
            await self.session.close()
    
    async def execute_ability(self, ability_name: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Execute an ability on the MCP server"""
        if not self.session:
            raise RuntimeError("MCP Client not initialized. Use async context manager.")
        
        start_time = datetime.utcnow()
        
        try:
            payload = {
                "ability": ability_name,
                "parameters": parameters,
                "timestamp": start_time.isoformat(),
                "client_id": f"langgraph_agent_{self.server_type.value}"
            }
            
            async with self.session.post(f"{self.server_url}/execute", json=payload) as response:
                if response.status == 200:
                    result = await response.json()
                    execution_time = (datetime.utcnow() - start_time).total_seconds() * 1000
                    
                    return {
                        "success": True,
                        "result": result,
                        "execution_time_ms": execution_time,
                        "server_type": self.server_type.value,
                        "ability": ability_name
                    }
                else:
                    error_text = await response.text()
                    return {
                        "success": False,
                        "error": f"HTTP {response.status}: {error_text}",
                        "server_type": self.server_type.value,
                        "ability": ability_name
                    }
                    
        except asyncio.TimeoutError:
            return {
                "success": False,
                "error": f"Timeout after {self.timeout}s",
                "server_type": self.server_type.value,
                "ability": ability_name
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "server_type": self.server_type.value,
                "ability": ability_name
            }
    
    async def health_check(self) -> bool:
        """Check if the MCP server is healthy"""
        if not self.session:
            return False
            
        try:
            async with self.session.get(f"{self.server_url}/health") as response:
                return response.status == 200
        except:
            return False
