import os
import json
import asyncio
from typing import List, Dict, Any
from mcp.client import create_session, StdioServerParameters
from mcp.client.stdio import stdio_client
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

class MCPServerManager:
    """Manages MCP servers using the official mcp library."""
    
    def __init__(self, name: str, command: List[str]):
        self.name = name
        self.command = command
        self.server_params = StdioServerParameters(
            command=command[0],
            args=command[1:]
        )
        self.session = None
        self.tools = []
    
    async def start(self):
        """Start the MCP server session."""
        try:
            print(f"🚀 Starting {self.name}...")
            self.session = await stdio_client(self.server_params)
            async with create_session(self.session) as session:
                # Initialize the session
                init_result = await session.initialize()
                print(f"✅ {self.name} initialized: {init_result}")
                
                # Get available tools
                tools_result = await session.list_tools()
                self.tools = tools_result.tools
                print(f"🔧 {self.name} provides {len(self.tools)} tools")
                
                # Keep the session alive for later use
                # Note: In a real implementation, we'd need to manage session lifecycle differently
                return True
                
        except Exception as e:
            print(f"❌ Failed to start {self.name}: {e}")
            return False
    
    async def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> str:
        """Call a tool on this server."""
        try:
            async with create_session(self.session) as session:
                result = await session.call_tool(tool_name, arguments)
                # Extract text content from the result
                if result.content:
                    text_parts = []
                    for content in result.content:
                        if hasattr(content, 'text'):
                            text_parts.append(content.text)
                        elif hasattr(content, 'type') and content.type == 'text':
                            text_parts.append(content.text)
                    return "\n".join(text_parts)
                return "Tool executed successfully (no content returned)"
        except Exception as e:
            return f"Error calling tool {tool_name}: {str(e)}"
    
    def get_tools_for_openai(self) -> List[Dict[str, Any]]:
        """Convert MCP tools to OpenAI tool format."""
        openai_tools = []
        for tool in self.tools:
            openai_tool = {
                "type": "function",
                "function": {
                    "name": tool.name,
                    "description": tool.description or f"Tool {tool.name} from {self.name}",
                    "parameters": tool.inputSchema
                }
            }
            openai_tools.append(openai_tool)
        return openai_tools

class DeepSeekMCPClient:
    def __init__(self):
        self.client = OpenAI(
            api_key=os.getenv("DEEPSEEK_API_KEY"),
            base_url="https://api.deepseek.com/v1"
        )
        self.servers = {}
        print("✅ DeepSeek client initialized")
    
    def add_server(self, name: str, command: List[str]):
        """Add an MCP server to manage."""
        self.servers[name] = MCPServerManager(name, command)
    
    async def start_servers(self):
        """Start all registered MCP servers."""
        print("🚀 Starting MCP servers with official mcp library...")
        
        successful_starts = 0
        for server_name, server in self.servers.items():
            if await server.start():
                successful_starts += 1
        
        print(f"🎉 {successful_starts}/{len(self.servers)} MCP servers ready!")
        return successful_starts > 0
    
    def get_available_tools(self):
        """Get available tools from all MCP servers."""
        tools = []
        for server_name, server in self.servers.items():
            server_tools = server.get_tools_for_openai()
            print(f"📋 {server_name} provides {len(server_tools)} tools")
            for tool in server_tools:
                print(f"   - {tool['function']['name']}: {tool['function']['description']}")
            tools.extend(server_tools)
        
        print(f"🔧 Total tools available: {len(tools)}")
        return tools
    
    async def execute_tool(self, tool_name: str, tool_args: dict) -> str:
        """Execute a tool by calling the appropriate MCP server."""
        print(f"🛠️  Executing: {tool_name}({tool_args})")
        
        # Find which server has this tool
        for server_name, server in self.servers.items():
            server_tool_names = [tool['function']['name'] for tool in server.get_tools_for_openai()]
            if tool_name in server_tool_names:
                print(f"  → Routing to {server_name}")
                result = await server.call_tool(tool_name, tool_args)
                print(f"✅ {tool_name} completed")
                return result
        
        return f"Error: Tool '{tool_name}' not found in any MCP server"
    
    async def chat_with_tools(self, user_message: str, max_tool_calls: int = 3) -> str:
        """Have a conversation with DeepSeek using real MCP tools."""
        messages = [
            {"role": "system", "content": """You are a helpful assistant with access to various tools via MCP (Model Context Protocol).
Use the available tools when needed to provide accurate, up-to-date information.
When using multiple tools, synthesize the information into a coherent response."""},
            {"role": "user", "content": user_message}
        ]
        
        tools = self.get_available_tools()
        
        for attempt in range(max_tool_calls):
            print(f"\n🔄 Conversation round {attempt + 1}")
            
            try:
                # Get response from DeepSeek
                response = self.client.chat.completions.create(
                    model="deepseek-chat",
                    messages=messages,
                    tools=tools,
                    tool_choice="auto"
                )
                
                message = response.choices[0].message
                messages.append(message)
                
                # Check if DeepSeek wants to use tools
                if message.tool_calls:
                    print(f"🔧 DeepSeek wants to use {len(message.tool_calls)} tool(s)")
                    
                    for tool_call in message.tool_calls:
                        tool_name = tool_call.function.name
                        tool_args = json.loads(tool_call.function.arguments)
                        
                        # Execute the tool via real MCP protocol
                        tool_result = await self.execute_tool(tool_name, tool_args)
                        
                        # Add tool result to conversation
                        messages.append({
                            "role": "tool", 
                            "tool_call_id": tool_call.id,
                            "content": tool_result
                        })
                else:
                    # No tool calls - final answer
                    print("✅ Final response ready")
                    return message.content
                    
            except Exception as e:
                return f"Error in conversation: {str(e)}"
        
        return "I've gathered the information but reached the maximum tool calls."

async def main():
    client = DeepSeekMCPClient()
    
    # Register our MCP servers with their actual commands
    client.add_server("github_explorer", ["python", "-m", "servers.github_explorer.server"])
    client.add_server("file_explorer", ["python", "-m", "servers.file_explorer.server"]) 
    client.add_server("weather", ["python", "-m", "servers.weather_location.server"])
    
    try:
        # Start servers with real MCP protocol
        if not await client.start_servers():
            print("❌ Failed to start one or more servers. Exiting.")
            return
        
        print("\n" + "="*60)
        print("🤖 DEEPSEEK MCP CLIENT WITH OFFICIAL MCP LIBRARY!")
        print("="*60)
        print("Using mcp library for proper protocol implementation")
        print("="*60)
        
        # Test with real protocol
        print("\n🧪 Testing with official MCP library...")
        
        # Show available tools
        client.get_available_tools()
        
        # Interactive chat
        print("\n💬 Entering interactive mode. Type 'quit' to exit.")
        while True:
            user_input = input("\n💬 You: ").strip()
            
            if user_input.lower() in ['quit', 'exit', 'bye']:
                break
                
            if not user_input:
                continue
                
            print("\n" + "─" * 50)
            response = await client.chat_with_tools(user_input)
            print(f"\n🧠 DeepSeek: {response}")
            print("─" * 50)
    
    except KeyboardInterrupt:
        print("\n\n👋 Goodbye!")
    except Exception as e:
        print(f"\n❌ Error: {e}")

if __name__ == "__main__":
    asyncio.run(main())