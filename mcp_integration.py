"""MCP (Model Context Protocol) integration for Claude Code.

This module enables connection to MCP servers, allowing Claude to access
external tools and resources like databases, APIs, file systems, etc.
"""

import asyncio
import json
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from enum import Enum
import subprocess
import sys



@dataclass
class MCPServer:
    """Configuration for an MCP server."""
    name: str
    command: str
    args: List[str]
    env: Optional[Dict[str, str]] = None
    description: str = ""
    enabled: bool = True


@dataclass
class MCPTool:
    """An MCP tool available from a server."""
    name: str
    description: str
    input_schema: Dict[str, Any]
    server_name: str


class MCPManager:
    """Manages MCP server connections and tool execution."""

    def __init__(self):
        """Initialize MCP manager."""
        self.servers: Dict[str, MCPServer] = {}
        self.server_processes: Dict[str, subprocess.Popen] = {}
        self.available_tools: Dict[str, MCPTool] = {}
        self.stdio_transports: Dict[str, Any] = {}

    def register_server(self, server: MCPServer):
        """Register an MCP server.

        Args:
            server: MCP server configuration
        """
        self.servers[server.name] = server

    def register_servers_from_config(self, config: Dict[str, Any]):
        """Register multiple MCP servers from configuration.

        Args:
            config: Dictionary with server configurations

        Example config:
            {
                "filesystem": {
                    "command": "npx",
                    "args": ["-y", "@modelcontextprotocol/server-filesystem", "/tmp"],
                    "description": "Access local filesystem"
                },
                "postgres": {
                    "command": "npx",
                    "args": ["-y", "@modelcontextprotocol/server-postgres",
                             "postgresql://localhost/mydb"],
                    "description": "PostgreSQL database access",
                    "env": {"PGPASSWORD": "secret"}
                }
            }
        """
        for name, server_config in config.items():
            server = MCPServer(
                name=name,
                command=server_config.get("command", ""),
                args=server_config.get("args", []),
                env=server_config.get("env"),
                description=server_config.get("description", ""),
                enabled=server_config.get("enabled", True)
            )
            self.register_server(server)

    async def start_server(self, server_name: str) -> bool:
        """Start an MCP server.

        Args:
            server_name: Name of the server to start

        Returns:
            True if started successfully
        """
        if server_name not in self.servers:
            raise ValueError(f"Unknown MCP server: {server_name}")

        server = self.servers[server_name]

        if not server.enabled:
            print(f"⚠️  MCP server '{server_name}' is disabled")
            return False

        try:
            # Start the server process
            env = dict(os.environ)
            if server.env:
                env.update(server.env)

            # Check if required env vars are set
            missing_vars = []
            if server.env:
                for key, value in server.env.items():
                    if not value:
                        missing_vars.append(key)

            if missing_vars:
                print(f"✗ Missing required environment variables: {', '.join(missing_vars)}")
                print(f"  Set them with: export {missing_vars[0]}=your-value")
                return False

            process = subprocess.Popen(
                [server.command] + server.args,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                env=env,
                text=True,
                bufsize=0
            )

            self.server_processes[server_name] = process

            # Initialize connection
            await self._initialize_connection(server_name, process)

            # List available tools
            await self._list_tools(server_name)

            print(f"✓ Started MCP server: {server_name}")
            return True

        except RuntimeError as e:
            print(f"✗ Failed to start MCP server '{server_name}': {e}")
            # Clean up
            if server_name in self.server_processes:
                process = self.server_processes[server_name]
                process.terminate()
                del self.server_processes[server_name]
            return False
        except Exception as e:
            print(f"✗ Failed to start MCP server '{server_name}': {e}")
            print(f"\nDebugging steps:")
            print(f"1. Test manually: {server.command} {' '.join(server.args)}")
            print(f"2. Check Node.js: node --version")
            if server.env:
                print(f"3. Check env vars: {', '.join(server.env.keys())}")
            return False

    async def _initialize_connection(self, server_name: str, process: subprocess.Popen):
        """Initialize MCP connection with server.

        Args:
            server_name: Server name
            process: Server process
        """
        # Give the process a moment to start
        await asyncio.sleep(0.5)

        # Check if process is still running
        if process.poll() is not None:
            # Process died
            stderr_output = process.stderr.read() if process.stderr else ""
            raise RuntimeError(
                f"MCP server '{server_name}' terminated immediately. "
                f"Error: {stderr_output}\n"
                f"Try running manually to see full error: {self.servers[server_name].command} "
                f"{' '.join(self.servers[server_name].args)}"
            )

        try:
            # Send initialize request
            init_request = {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {
                        "tools": {}
                    },
                    "clientInfo": {
                        "name": "claude-code",
                        "version": "1.0.0"
                    }
                }
            }

            # Send via stdin
            process.stdin.write(json.dumps(init_request) + "\n")
            process.stdin.flush()

            # Read response from stdout with timeout
            try:
                response_line = await asyncio.wait_for(
                    asyncio.to_thread(process.stdout.readline),
                    timeout=5.0
                )
            except asyncio.TimeoutError:
                raise RuntimeError(
                    f"MCP server '{server_name}' did not respond to initialization. "
                    f"The server may not be compatible or may require additional setup."
                )

            if response_line:
                response = json.loads(response_line)
                if "result" in response:
                    print(f"  ✓ Initialized connection to {server_name}")

                    # Send initialized notification
                    initialized_notification = {
                        "jsonrpc": "2.0",
                        "method": "notifications/initialized"
                    }
                    process.stdin.write(json.dumps(initialized_notification) + "\n")
                    process.stdin.flush()
                elif "error" in response:
                    raise RuntimeError(f"MCP server error: {response['error']}")
            else:
                raise RuntimeError(f"No response from MCP server '{server_name}'")
        except:
            pass

    async def _list_tools(self, server_name: str):
        """List tools available from MCP server.

        Args:
            server_name: Server name
        """
        process = self.server_processes.get(server_name)
        if not process:
            return

        # Send tools/list request
        list_request = {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/list"
        }

        process.stdin.write(json.dumps(list_request) + "\n")
        process.stdin.flush()

        # Read response
        response_line = process.stdout.readline()
        if response_line:
            response = json.loads(response_line)
            if "result" in response and "tools" in response["result"]:
                for tool_data in response["result"]["tools"]:
                    tool = MCPTool(
                        name=tool_data["name"],
                        description=tool_data.get("description", ""),
                        input_schema=tool_data.get("inputSchema", {}),
                        server_name=server_name
                    )
                    self.available_tools[f"{server_name}:{tool.name}"] = tool

                print(f"  ✓ Loaded {len(response['result']['tools'])} tools from {server_name}")

    async def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Call an MCP tool.

        Args:
            tool_name: Tool name (format: "server_name:tool_name")
            arguments: Tool arguments

        Returns:
            Tool result
        """
        if tool_name not in self.available_tools:
            raise ValueError(f"Unknown MCP tool: {tool_name}")

        tool = self.available_tools[tool_name]
        process = self.server_processes.get(tool.server_name)

        if not process:
            raise RuntimeError(f"MCP server '{tool.server_name}' is not running")

        # Send tool call request
        call_request = {
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {
                "name": tool.name,
                "arguments": arguments
            }
        }

        process.stdin.write(json.dumps(call_request) + "\n")
        process.stdin.flush()

        # Read response
        response_line = process.stdout.readline()
        if response_line:
            response = json.loads(response_line)
            if "result" in response:
                return response["result"]
            elif "error" in response:
                raise RuntimeError(f"MCP tool error: {response['error']}")

        raise RuntimeError("No response from MCP server")

    async def stop_server(self, server_name: str):
        """Stop an MCP server.

        Args:
            server_name: Name of server to stop
        """
        process = self.server_processes.get(server_name)
        if process:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()

            del self.server_processes[server_name]
            print(f"✓ Stopped MCP server: {server_name}")

    async def stop_all_servers(self):
        """Stop all running MCP servers."""
        for server_name in list(self.server_processes.keys()):
            await self.stop_server(server_name)

    def get_available_tools(self) -> List[MCPTool]:
        """Get list of all available MCP tools.

        Returns:
            List of available tools
        """
        return list(self.available_tools.values())

    def get_tools_by_server(self, server_name: str) -> List[MCPTool]:
        """Get tools from a specific server.

        Args:
            server_name: Server name

        Returns:
            List of tools from that server
        """
        return [
            tool for tool in self.available_tools.values()
            if tool.server_name == server_name
        ]

    def get_tool_summary(self) -> str:
        """Get formatted summary of available MCP tools.

        Returns:
            Formatted summary string
        """
        if not self.available_tools:
            return "No MCP tools available"

        summary = "Available MCP Tools:\n"
        summary += "=" * 60 + "\n\n"

        # Group by server
        servers = {}
        for tool in self.available_tools.values():
            if tool.server_name not in servers:
                servers[tool.server_name] = []
            servers[tool.server_name].append(tool)

        for server_name, tools in servers.items():
            server = self.servers.get(server_name)
            desc = server.description if server else ""

            summary += f"Server: {server_name}\n"
            if desc:
                summary += f"  {desc}\n"
            summary += f"  Tools: {len(tools)}\n\n"

            for tool in tools:
                summary += f"  • {tool.name}\n"
                summary += f"    {tool.description}\n"
            summary += "\n"

        return summary


# Import os for environment variables
import os

# Example configurations for common MCP servers
COMMON_MCP_SERVERS = {
    "filesystem": {
        "command": "npx",
        "args": ["-y", "@modelcontextprotocol/server-filesystem", "/tmp"],
        "description": "Access local filesystem (read/write files)",
        "enabled": False  # Disabled by default for safety
    },
    "postgres": {
        "command": "npx",
        "args": ["-y", "@modelcontextprotocol/server-postgres",
                 "postgresql://localhost/mydb"],
        "description": "PostgreSQL database access",
        "enabled": False
    },
    "github": {
        "command": "npx",
        "args": ["-y", "@modelcontextprotocol/server-github"],
        "description": "GitHub repository access",
        "env": {"GITHUB_TOKEN": os.getenv("GITHUB_TOKEN", "")},
        "enabled": False
    },
    "brave-search": {
        "command": "npx",
        "args": ["-y", "@modelcontextprotocol/server-brave-search"],
        "description": "Brave Search API",
        "env": {"BRAVE_API_KEY": os.getenv("BRAVE_API_KEY", "")},
        "enabled": False
    },
    "tavily": {
        "command": "npx",
        "args": ["-y", "@tavily/mcp"],
        "description": "Tavily AI Search API - optimized for AI agents",
        "env": {"TAVILY_API_KEY": os.getenv("TAVILY_API_KEY", "")},
        "enabled": False
    },
    "google-drive": {
        "command": "npx",
        "args": ["-y", "@modelcontextprotocol/server-gdrive"],
        "description": "Google Drive access",
        "enabled": False
    },
    "slack": {
        "command": "npx",
        "args": ["-y", "@modelcontextprotocol/server-slack"],
        "description": "Slack workspace access",
        "env": {"SLACK_BOT_TOKEN": os.getenv("SLACK_BOT_TOKEN", "")},
        "enabled": False
    }
}