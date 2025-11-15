import asyncio
import os
from typing import Dict, List, Any

import sys

sys.path.append(os.path.dirname(__file__))
from mcp_protocol import MCPServerConnection, ToolCallResult


class MCPServerManager:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(MCPServerManager, cls).__new__(cls)
            cls._instance.servers = {}
            cls._instance.allowed_roots = [
                {"uri": f"file:///{os.getcwd()}", "name": "Project Root"}
            ]
        return cls._instance

    def register_server(self, name: str, command: List[str]):
        """Register a server configuration (does not start it yet)."""
        self.servers[name] = MCPServerConnection(name, command, self.allowed_roots)

    async def start_all(self) -> bool:
        """Start all registered servers in parallel."""
        print("🚀 Manager: Starting all MCP servers...")
        tasks = [server.start() for server in self.servers.values()]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        success_count = sum(1 for r in results if r is True)
        print(f"✅ Manager: {success_count}/{len(self.servers)} servers ready.")
        return success_count > 0

    def get_tools(self, filter_names: List[str] = None) -> List[Dict]:
        """
        Get tools from all connected servers.
        If filter_names is provided, ONLY return tools that match those names.
        """
        all_tools = []
        for server in self.servers.values():
            server_tools = server.get_tools_for_openai()

            if filter_names is None:
                all_tools.extend(server_tools)
            else:
                # Only add tools if their function name is in the allowed list
                for tool in server_tools:
                    if tool["function"]["name"] in filter_names:
                        all_tools.append(tool)

        return all_tools

    async def execute_tool(self, tool_name: str, tool_args: dict) -> tuple[bool, str]:
        """Finds the right server for the tool and executes it."""
        for name, server in self.servers.items():
            # Check if this server owns the tool
            if any(t.name == tool_name for t in server.tools):
                result = await server.call_tool(tool_name, tool_args)
                if result.success:
                    return True, result.content
                else:
                    return False, f"Error from {name}: {result.error}"

        return False, f"Tool {tool_name} not found."

    def stop_all(self):
        print("🛑 Manager: Stopping servers...")
        for server in self.servers.values():
            server.stop()
