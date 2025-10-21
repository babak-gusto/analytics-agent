"""
Generic MCP Service Layer

This service provides a generic interface to Model Context Protocol (MCP) servers.
It has ZERO knowledge of what specific MCP servers are configured or what tools they provide.

Key Principles:
- Discover tools dynamically from any MCP server
- Execute tools without knowing their names or purposes
- Load prompts from MCP servers generically
- Support multiple transport types (stdio, HTTP)
"""

import asyncio
import json
import logging
import os
from typing import Any, Dict, List, Optional
from pathlib import Path

logger = logging.getLogger(__name__)


class MCPTransport:
    """Base class for MCP transports"""
    
    async def send_request(self, method: str, params: Optional[Dict] = None) -> Dict:
        """Send JSON-RPC request to MCP server"""
        raise NotImplementedError
    
    async def initialize(self):
        """Initialize the transport"""
        pass
    
    async def close(self):
        """Close the transport"""
        pass


class MCPStdioTransport(MCPTransport):
    """MCP transport over stdio (local subprocess) using asyncio"""
    
    def __init__(self, command: str, args: List[str], env: Dict[str, str], timeout: float = 30.0):
        self.command = command
        self.args = args
        self.env = env
        self.process: Optional[asyncio.subprocess.Process] = None
        self.request_id = 0
        self._stderr_task: Optional[asyncio.Task] = None
        self.timeout = timeout  # Configurable timeout per server
        
    async def _consume_stderr(self):
        """Consume stderr in background to prevent pipe blocking"""
        if not self.process or not self.process.stderr:
            return
        
        try:
            while True:
                line = await self.process.stderr.readline()
                if not line:
                    break
                
                # Log stderr output at debug level
                decoded_line = line.decode('utf-8', errors='replace').rstrip()
                if decoded_line:
                    logger.debug(f"[MCP stderr] {decoded_line}")
        except Exception as e:
            logger.debug(f"stderr consumer error: {e}")
        
    async def initialize(self):
        """Start the MCP server process"""
        # Resolve environment variables
        resolved_env = os.environ.copy()
        for key, value in self.env.items():
            # Replace ${VAR} with environment variable
            if value.startswith("${") and value.endswith("}"):
                env_var = value[2:-1]
                resolved_env[key] = os.environ.get(env_var, "")
            else:
                resolved_env[key] = value
        
        # Start subprocess with asyncio
        # Set limit to 10MB to handle large tool responses (like show_metrics)
        self.process = await asyncio.create_subprocess_exec(
            self.command,
            *self.args,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            env=resolved_env,
            limit=10 * 1024 * 1024,  # 10MB limit for large responses
        )
        
        # Start stderr consumer in background
        self._stderr_task = asyncio.create_task(self._consume_stderr())
        
        # Send MCP initialization handshake
        init_response = await self.send_request("initialize", {
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "clientInfo": {
                "name": "analytics-agent",
                "version": "2.0.0"
            }
        })
        
        logger.info(f"MCP server initialized: {init_response}")
        
        # Send initialized notification (required by MCP protocol)
        initialized_notif = {
            "jsonrpc": "2.0",
            "method": "notifications/initialized"
        }
        notif_line = json.dumps(initialized_notif) + "\n"
        self.process.stdin.write(notif_line.encode('utf-8'))
        await self.process.stdin.drain()
        
    async def send_request(self, method: str, params: Optional[Dict] = None) -> Dict:
        """Send JSON-RPC request over stdio"""
        if not self.process or not self.process.stdin:
            raise RuntimeError("MCP process not started")
        
        self.request_id += 1
        request = {
            "jsonrpc": "2.0",
            "id": self.request_id,
            "method": method,
            "params": params or {}
        }
        
        # Send request
        request_line = json.dumps(request) + "\n"
        self.process.stdin.write(request_line.encode('utf-8'))
        await self.process.stdin.drain()
        
        # Read response (with timeout to prevent hanging)
        try:
            response_line = await asyncio.wait_for(
                self.process.stdout.readline(),
                timeout=self.timeout
            )
        except asyncio.TimeoutError:
            raise RuntimeError(f"MCP server timeout ({self.timeout}s) waiting for response to {method}")
        
        if not response_line:
            raise RuntimeError("MCP server closed connection")
        
        response = json.loads(response_line.decode('utf-8'))
        
        if "error" in response:
            raise RuntimeError(f"MCP error: {response['error']}")
        
        return response.get("result", {})
    
    async def close(self):
        """Close the MCP server process"""
        if self.process:
            # Cancel stderr consumer
            if self._stderr_task:
                self._stderr_task.cancel()
                try:
                    await self._stderr_task
                except asyncio.CancelledError:
                    pass
            
            # Terminate process
            self.process.terminate()
            try:
                await asyncio.wait_for(self.process.wait(), timeout=5.0)
            except asyncio.TimeoutError:
                self.process.kill()
                await self.process.wait()
            
            self.process = None


class MCPHttpTransport(MCPTransport):
    """MCP transport over HTTP (remote server)"""
    
    def __init__(self, url: str, headers: Dict[str, str]):
        self.url = url
        self.headers = headers
        self.request_id = 0
        
    async def send_request(self, method: str, params: Optional[Dict] = None) -> Dict:
        """Send JSON-RPC request over HTTP (supports SSE responses)"""
        import httpx
        import json
        
        self.request_id += 1
        request = {
            "jsonrpc": "2.0",
            "id": self.request_id,
            "method": method,
            "params": params or {}
        }
        
        # Merge default headers with user-provided headers
        request_headers = {
            "Content-Type": "application/json",
            **self.headers
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                self.url,
                json=request,
                headers=request_headers,
                timeout=30.0
            )
            response.raise_for_status()
            
            # Check if response is Server-Sent Events (SSE) format
            content_type = response.headers.get("content-type", "")
            if "text/event-stream" in content_type:
                # Parse SSE format: event: message\ndata: {...}\n\n
                text = response.text
                lines = text.strip().split('\n')
                for line in lines:
                    if line.startswith('data: '):
                        data_str = line[6:]  # Remove 'data: ' prefix
                        result = json.loads(data_str)
                        if "error" in result:
                            raise RuntimeError(f"MCP error: {result['error']}")
                        return result.get("result", {})
                # No data found
                raise RuntimeError("SSE response contained no data")
            else:
                # Regular JSON response
                result = response.json()
                if "error" in result:
                    raise RuntimeError(f"MCP error: {result['error']}")
                return result.get("result", {})


class MCPService:
    """
    Generic MCP Service
    
    Provides a clean interface to discover and execute tools from any MCP server.
    Has ZERO knowledge of what tools exist or what they do.
    """
    
    def __init__(self, config_path: str = "config/mcp_config.json"):
        self.config_path = config_path
        self.servers: Dict[str, MCPTransport] = {}
        self.tools_cache: Dict[str, List[Dict]] = {}
        
    async def initialize(self):
        """Initialize all configured MCP servers"""
        config = self._load_config()
        
        for server_name, server_config in config.get("servers", {}).items():
            try:
                transport = self._create_transport(server_config)
                await transport.initialize()
                self.servers[server_name] = transport
                logger.info(f"Initialized MCP server: {server_name}")
            except Exception as e:
                logger.error(f"Failed to initialize MCP server {server_name}: {e}")
                # Continue with other servers
        
        if not self.servers:
            raise RuntimeError("No MCP servers could be initialized")
    
    def _load_config(self) -> Dict:
        """Load MCP configuration"""
        with open(self.config_path) as f:
            return json.load(f)
    
    def _create_transport(self, config: Dict) -> MCPTransport:
        """Create appropriate transport based on config"""
        transport_type = config.get("type", "stdio")
        
        if transport_type == "stdio":
            # Get timeout from config, default to 30s (except for known slow servers)
            timeout = config.get("timeout", 30.0)
            return MCPStdioTransport(
                command=config["command"],
                args=config["args"],
                env=config.get("env", {}),
                timeout=timeout
            )
        elif transport_type == "http":
            return MCPHttpTransport(
                url=config["url"],
                headers=config.get("headers", {})
            )
        else:
            raise ValueError(f"Unsupported transport type: {transport_type}")
    
    async def get_tools(self, server_name: str) -> List[Dict]:
        """
        Get tools from a specific MCP server.
        
        Returns list of tool definitions for the specified server.
        """
        if server_name not in self.servers:
            raise ValueError(f"Unknown MCP server: {server_name}")
        
        # Check cache first
        if server_name in self.tools_cache:
            return self.tools_cache[server_name]
        
        try:
            transport = self.servers[server_name]
            result = await transport.send_request("tools/list")
            tools = result.get("tools", [])
            
            # Cache the tools
            self.tools_cache[server_name] = tools
            logger.debug(f"Discovered {len(tools)} tools from {server_name}")
            return tools
        except Exception as e:
            logger.error(f"Failed to get tools from {server_name}: {e}")
            return []
    
    async def list_tools(self) -> List[Dict]:
        """
        Discover all tools from all MCP servers.
        
        Returns list of tool definitions with _mcp_server field added.
        """
        all_tools = []
        
        for server_name, transport in self.servers.items():
            try:
                tools = await self.get_tools(server_name)
                
                # Add server name to each tool
                for tool in tools:
                    tool_with_server = tool.copy()
                    tool_with_server["_mcp_server"] = server_name
                    all_tools.append(tool_with_server)
                
                logger.info(f"Discovered {len(tools)} tools from {server_name}")
            except Exception as e:
                logger.error(f"Failed to list tools from {server_name}: {e}")
        
        return all_tools
    
    async def call_tool(
        self, 
        tool_name: str, 
        arguments: Dict[str, Any],
        server_name: Optional[str] = None
    ) -> Any:
        """
        Execute a tool on an MCP server.
        
        If server_name is provided, uses that server.
        Otherwise, tries to find the tool across all servers.
        """
        # If server specified, use it
        if server_name:
            if server_name not in self.servers:
                raise ValueError(f"Unknown MCP server: {server_name}")
            
            transport = self.servers[server_name]
            result = await transport.send_request("tools/call", {
                "name": tool_name,
                "arguments": arguments
            })
            return result
        
        # Otherwise, try to find tool across all servers
        tools = await self.list_tools()
        matching_tools = [t for t in tools if t["name"] == tool_name]
        
        if not matching_tools:
            raise ValueError(f"Tool not found: {tool_name}")
        
        if len(matching_tools) > 1:
            logger.warning(f"Multiple servers have tool {tool_name}, using first")
        
        server_name = matching_tools[0]["_mcp_server"]
        return await self.call_tool(tool_name, arguments, server_name)
    
    async def list_prompts(self) -> List[Dict]:
        """
        Discover all prompts from all MCP servers.
        
        Returns list of prompt definitions with _mcp_server field added.
        """
        all_prompts = []
        
        for server_name, transport in self.servers.items():
            try:
                result = await transport.send_request("prompts/list")
                prompts = result.get("prompts", [])
                
                # Add server name to each prompt
                for prompt in prompts:
                    prompt["_mcp_server"] = server_name
                    all_prompts.append(prompt)
                
                logger.info(f"Discovered {len(prompts)} prompts from {server_name}")
            except Exception as e:
                # Not all MCP servers support prompts - this is OK
                logger.debug(f"No prompts from {server_name}: {e}")
        
        return all_prompts
    
    async def get_prompt(self, prompt_name: str, server_name: str) -> Dict:
        """Get a specific prompt's content from an MCP server"""
        if server_name not in self.servers:
            raise ValueError(f"Unknown MCP server: {server_name}")
        
        transport = self.servers[server_name]
        result = await transport.send_request("prompts/get", {
            "name": prompt_name,
            "arguments": {}
        })
        return result
    
    async def close(self):
        """Close all MCP server connections"""
        for server_name, transport in self.servers.items():
            try:
                await transport.close()
                logger.info(f"Closed MCP server: {server_name}")
            except Exception as e:
                logger.error(f"Error closing {server_name}: {e}")
