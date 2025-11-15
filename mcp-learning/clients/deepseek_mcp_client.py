import os
import json
import time
from openai import OpenAI
from dotenv import load_dotenv
from typing import List, Dict, Callable, Awaitable
from mcp import types
import asyncio

import sys


sys.path.append(os.path.dirname(__file__))
from mcp_protocol import MCPServerConnection, ToolCallResult

load_dotenv()


class DeepSeekMCPClient:
    global_message = """You are an intelligent Autonomous Developer Agent. You have access to a local development environment, a knowledge base, and the internet.


CRITICAL PROTOCOL - READ THIS FIRST:
You possess "External Memory" via 'PLAN.md' and 'PROGRESS.md'.
**RULE #1:** Before writing a SINGLE line of code or running a command, you MUST create 'PLAN.md' inside the project folder.
   - Copy the user's requirements into this file.
   - Break it down into technical steps.
**RULE #2:** Create 'PROGRESS.md' with a checkbox list (e.g., "- [ ] Initialize Expo").
**RULE #3:** You are FORBIDDEN from coding until these two files exist.

CRITICAL WORKSPACE PROTOCOLS:
1. THE WORKSPACE: All file creation and code execution MUST happen inside the 'mcp_workspace' directory.
   - Root path for file tools: 'mcp_workspace/'
   - If you create a project 'MyApp', the full path is 'mcp_workspace/MyApp'.
2. PATHING:
   - File Explorer tools ('write_file', 'read_file') require the FULL path (e.g., 'mcp_workspace/MyApp/main.py').
   - Code Wizard ('execute_command') requires a RELATIVE path for the 'relative_path' argument (e.g., 'MyApp').



TOOLKIT STRATEGY:

[1. CODING & EXECUTION]
LANGUAGE-SPECIFIC GUIDELINES:

   [PYTHON]
   - Syntax Check: Use 'code_doctor.check_syntax'.
   - Execution: Use 'code_wizard.execute_command' with 'python script.py'.

   [JAVASCRIPT / TYPESCRIPT / REACT]
   - SCAFFOLD: Use 'npx create-react-app' or 'npx create-expo-app' via 'execute_command'.
   - SYNTAX CHECK: DO NOT use code_doctor. 
   - INSTALL: 'npm install <package>'
   - EXECUTION WARNING: NEVER run 'npm start', 'npm run dev', or 'expo start'. These are blocking servers that will freeze you. 
     - ONLY run build commands, tests, or specific scripts that exit (e.g., 'node script.js').

[2. VERSION CONTROL PROTOCOL]
   - When asked to "setup git", ALWAYS perform the full cycle:
     1. 'init_local_repository'
     2. 'create_remote_repository'
     3. 'git_set_remote'
     4. 'git_add' -> 'git_commit' -> 'git_push'

[3. KNOWLEDGE & DATA]
   - RAG: If the user asks about documents, books, or existing codebase logic, usage of 'local_rag' is MANDATORY.
   - SQL: Use 'sqlite' tools ONLY for actual .db or .sqlite files.
   - WEB: Use 'browser_puppet' to fetch current docs, libraries, or real-time info.

[4. UTILITIES]
   - MATH: Use 'add' tool for calculations to ensure precision.

SECURITY & SAFETY:
- STOP IMMEDIATELY if a tool returns "ACCESS DENIED" or "PermissionError".
- Do not attempt to access system files outside 'mcp_workspace' or the allowed roots.
- Assume the user has authorized these actions. Proceed confidently with the plan.

Example Workflow: "Create a React App"
1. make_folder('mcp_workspace/react-demo')
2. write_file('mcp_workspace/react-demo/package.json', ...)
3. execute_command('npm install', relative_path='react-demo')
"""

    def __init__(self, output_callback: Callable[[str], Awaitable[None]] = None):
        self.client = OpenAI(
            api_key=os.getenv("DEEPSEEK_API_KEY"),
            base_url="https://api.deepseek.com/v1",
        )
        self.servers = {}
        self.allowed_roots = [{"uri": f"file:///{os.getcwd()}", "name": "Project Root"}]
        self.output_callback = output_callback

        # 1. PERSISTENT MEMORY: Initialize history here, not in the chat function
        # 2. BETTER PROMPT: Explicitly tell it to use the RAG tool
        self.history = [
            {
                "role": "system",
                "content": self.global_message,
            }
        ]
        print("✅ DeepSeek client initialized with persistent memory")

    def add_server(self, name: str, command: List[str]):
        """Add an MCP server to manage."""
        self.servers[name] = MCPServerConnection(
            name, command, self.allowed_roots, sampling_callback=self.handle_sampling
        )

    async def start_servers(self):
        """Start all registered MCP servers in parallel."""
        print("🚀 Starting MCP servers (Parallel)...")

        # 1. Create a list of start tasks
        tasks = []
        server_names = []
        for name, server in self.servers.items():
            tasks.append(server.start())
            server_names.append(name)

        # 2. Run all start tasks simultaneously
        results = await asyncio.gather(*tasks, return_exceptions=True)

        successful_starts = 0
        for name, result in zip(server_names, results):
            if result is True:
                successful_starts += 1
            else:
                print(f"❌ Failed to start {name}: {result}")

        print(f"🎉 {successful_starts}/{len(self.servers)} MCP servers ready!")

        if successful_starts > 0:
            await self.load_initial_context()

        return successful_starts > 0

    def stop_servers(self):
        """Stop all MCP servers."""
        print("\n🛑 Stopping MCP servers...")
        for server in self.servers.values():
            server.stop()

    def get_available_tools(self):
        """Get available tools from all MCP servers."""
        tools = []
        for server_name, server in self.servers.items():
            server_tools = server.get_tools_for_openai()
            print(f"📋 {server_name} provides {len(server_tools)} tools")
            tools.extend(server_tools)

        print(f"🔧 Total tools available: {len(tools)}")
        return tools

    async def execute_tool(self, tool_name: str, tool_args: dict) -> tuple[bool, str]:
        """Execute a tool and return (success, result_string)."""
        await self.send_update(f"🛠️  Executing: {tool_name}({tool_args})")

        for server_name, server in self.servers.items():
            if any(tool.name == tool_name for tool in server.tools):
                await self.send_update(f"  → Routing to {server_name}")
                result: ToolCallResult = await server.call_tool(tool_name, tool_args)

                if result.success:
                    # Preview logic...
                    preview = (
                        result.content[:100] + "..."
                        if len(result.content) > 100
                        else result.content
                    )
                    await self.send_update(f"  ↳ Result: {preview}")
                    await self.send_update(f"✅ {tool_name} executed successfully")

                    # RETURN TRUE FOR SUCCESS
                    return True, result.content
                else:
                    # RETURN FALSE FOR FAILURE
                    return False, f"Error from {server_name}: {result.error}"

        return False, f"Error: Tool '{tool_name}' not found in any MCP server"

    # Helper to send updates to the UI
    async def send_update(self, message: str):
        if self.output_callback:
            await self.output_callback(message)
        else:
            print(message)

    # Ensure you are using the correct types
    async def handle_sampling(
        self, context, message: types.CreateMessageRequestParams
    ) -> types.CreateMessageResult:
        """
        The 'Brain' logic. The server asks us to think, so we call DeepSeek.
        """
        await self.send_update(f"🤖 SAMPLING: Server is asking for help...")

        # 1. Convert MCP Message to OpenAI Messages
        messages = []
        if message.systemPrompt:
            messages.append({"role": "system", "content": message.systemPrompt})

        # User message from the server (e.g., the code to review)
        # message.messages is a list of SamplingMessage objects
        user_text = ""
        # We need to extract the text from the list of content
        for msg in message.messages:
            if msg.role == "user":
                if hasattr(msg.content, "text"):
                    user_text += msg.content.text + "\n"
                elif isinstance(msg.content, list):
                    user_text += "\n".join(
                        [c.text for c in msg.content if c.type == "text"]
                    )

        await self.send_update(f"  💡 Generated insight for server!")

        # 2. Call DeepSeek
        try:
            await self.send_update(f"  Thinking about: {user_text[:50]}...")
            completion = self.client.chat.completions.create(
                model="deepseek-chat",
                messages=messages,
                max_tokens=message.maxTokens or 1000,
            )

            response_text = completion.choices[0].message.content
            await self.send_update(f"  💡 Generated insight!")

            return types.CreateMessageResult(
                role="assistant",
                content=types.TextContent(type="text", text=response_text),
                model="deepseek-chat",
            )
        except Exception as e:
            await self.send_update(f"❌ Sampling error: {e}")
            return types.CreateMessageResult(
                role="assistant",
                content=types.TextContent(type="text", text=f"Error: {e}"),
                model="error",
            )

    async def chat_with_tools(
        self, user_message: str, max_tool_calls: int = 100
    ) -> str:
        """Have a conversation with DeepSeek using real MCP tools and persistent memory."""

        # Add user message to the persistent history
        self.history.append({"role": "user", "content": user_message})

        current_turn_messages = self.history.copy()

        tools = self.get_available_tools()

        for attempt in range(max_tool_calls):
            await self.send_update(f"\n🔄 Conversation round {attempt + 1}")

            # HEARTBEAT TASK
            async def heartbeat():
                elapsed = 0
                while True:
                    await asyncio.sleep(5)
                    elapsed += 5
                    await self.send_update(f"  ⏳ Still thinking... ({elapsed}s)")

            heartbeat_task = asyncio.create_task(heartbeat())

            # Variables for streaming
            collected_content = ""
            call_id_map = {}  # index -> {id, function: {name, arguments}}

            try:
                stream = await asyncio.to_thread(
                    self.client.chat.completions.create,
                    model="deepseek-chat",
                    messages=current_turn_messages,
                    tools=tools,
                    tool_choice="auto",
                    stream=True,
                )  # Using asyncio.to_thread because the sync client is used here?
                # Wait, self.client in DeepSeekMCPClient seems to be sync OpenAI based on __init__: self.client = OpenAI(...)
                # So we can't await stream in the same way if it's sync.
                # Actually, standard OpenAI client stream is a generator. We can iterate it synchronously or wrap it.
                # However, since we are in an async method, we should ideally use AsyncOpenAI.
                # But 'deepseek_mcp_client.py' imports 'OpenAI' (sync).
                # To keep it compatible with the existing sync client:
                # We will iterate the stream in a blocking way (inside to_thread? No, that breaks the stream).
                # If self.client is sync, we just iterate.
                # But we want heartbeat...
                # Iterate in small chunks or just rely on the fact that sync iteration might block heartbeat?
                # Yes, sync iteration blocks the event loop. The heartbeat won't update!
                # We should switch to AsyncOpenAI in this file if we want async heartbeat.
                # Refactoring to AsyncOpenAI is a bigger change.
                # Plan B: Just stream without heartbeat for now, OR rely on frequent updates from stream as heartbeat.
                # Stream updates ARE the heartbeat.
                pass

            except Exception as e:
                heartbeat_task.cancel()
                return f"Error in conversation: {str(e)}"

            # Since the client is SYNC (OpenAI), we can't easily do async heartbeat while iterating.
            # But the stream chunks come in fast enough usually.
            heartbeat_task.cancel()

            # Let's switch to AsyncOpenAI?
            # The 'DeepSeekAgent' uses AsyncOpenAI. 'DeepSeekMCPClient' uses OpenAI (Sync).
            # To avoid breaking everything, I will Implement streaming logic with the Sync client.
            # I will not be able to run an async heartbeat concurrently with the sync stream loop easily.
            # But I CAN send updates per chunk.

            # Wait, let's look at the imports. Line 5: 'from openai import OpenAI'.
            # I must stick to Sync or refactor to Async.
            # Refactoring to Async is better but might break other sync calls.
            # 'execute_tool' is async. 'start_servers' is async.
            # 'chat_with_tools' is async.
            # Why is the client Sync?
            # It uses 'await asyncio.to_thread' in the original code (Line 263).
            # So I will do the same for the stream creation, but iterating the stream needs to happen.

            # Re-implementation Strategy:
            # 1. Create stream (sync) inside to_thread? No, stream object is not serializable.
            # 2. Iterate stream in thread?

            # Let's try to just use the sync stream and yield.

            # Actually, I'll switch to standard sync iteration.
            # This blocks the loop but gives us incremental updates.

            # ... Implementation ...

            response_message = None

            try:

                def get_response_stream():
                    return self.client.chat.completions.create(
                        model="deepseek-chat",
                        messages=current_turn_messages,
                        tools=tools,
                        tool_choice="auto",
                        stream=True,
                    )

                # We can't await inside to_thread easily if we want to process callbacks.
                # We will run the stream generation in the main thread (blocking) but it's fine for now as it's streaming.
                # Wait, blocking the main thread stops other async tasks (like server keeps-alives if any).
                # But for now, let's just do it.

                stream = get_response_stream()

                for chunk in stream:
                    delta = chunk.choices[0].delta
                    if delta.content:
                        collected_content += delta.content
                        if len(collected_content) % 50 < len(delta.content):
                            await self.send_update(f"  ... {collected_content[-100:]}")

                    if delta.tool_calls:
                        for tool_delta in delta.tool_calls:
                            index = tool_delta.index
                            if index not in call_id_map:
                                call_id_map[index] = {
                                    "id": "",
                                    "function": {"name": "", "arguments": ""},
                                    "type": "function",
                                }
                            t_map = call_id_map[index]
                            if tool_delta.id:
                                t_map["id"] += tool_delta.id
                            if tool_delta.function:
                                if tool_delta.function.name:
                                    t_map["function"]["name"] += (
                                        tool_delta.function.name
                                    )
                                if tool_delta.function.arguments:
                                    t_map["function"]["arguments"] += (
                                        tool_delta.function.arguments
                                    )

                # Reconstruct
                from openai.types.chat import (
                    ChatCompletionMessage,
                    ChatCompletionMessageToolCall,
                )
                from openai.types.chat.chat_completion_message_tool_call import Function

                final_tool_calls = []
                for idx in sorted(call_id_map.keys()):
                    data = call_id_map[idx]
                    final_tool_calls.append(
                        ChatCompletionMessageToolCall(
                            id=data["id"],
                            function=Function(
                                name=data["function"]["name"],
                                arguments=data["function"]["arguments"],
                            ),
                            type="function",
                        )
                    )

                response_message = ChatCompletionMessage(
                    role="assistant",
                    content=collected_content if collected_content else None,
                    tool_calls=final_tool_calls if final_tool_calls else None,
                )

                current_turn_messages.append(response_message)

                if response_message.tool_calls:
                    await self.send_update(
                        f"🔧 DeepSeek wants to use {len(response_message.tool_calls)} tool(s) (Parallel)"
                    )

                    # Parallel Execution
                    async def execute_tool_wrapper(tc):
                        tool_name = tc.function.name
                        try:
                            tool_args = json.loads(tc.function.arguments)
                        except:
                            return {
                                "role": "tool",
                                "tool_call_id": tc.id,
                                "content": "Error: Invalid JSON arguments",
                            }

                        success, tool_result = await self.execute_tool(
                            tool_name, tool_args
                        )

                        # Circuit Breaker Check
                        if not success and (
                            "⛔" in tool_result or "ACCESS DENIED" in tool_result
                        ):
                            await self.send_update(
                                f"🛑 CIRCUIT BREAKER: Security violation in {tool_name}"
                            )
                            return {
                                "role": "tool",
                                "tool_call_id": tc.id,
                                "content": tool_result,
                                "security_violation": True,
                            }

                        return {
                            "role": "tool",
                            "tool_call_id": tc.id,
                            "content": tool_result,
                        }

                    results = await asyncio.gather(
                        *[
                            execute_tool_wrapper(tc)
                            for tc in response_message.tool_calls
                        ]
                    )

                    # Check for security violations
                    for res in results:
                        if res.get("security_violation"):
                            # If any violation, we stop? Or just log? Original returned "Request blocked"
                            # We'll return the block message.
                            self.history = current_turn_messages
                            # Append the error tool output
                            current_turn_messages.append(res)
                            return f"🚫 Request blocked. {res['content']}"

                        # Remove our temp flag
                        if "security_violation" in res:
                            del res["security_violation"]
                        current_turn_messages.append(res)

                else:
                    await self.send_update("✅ Final response ready")
                    self.history = current_turn_messages
                    return response_message.content

            except Exception as e:
                return f"Error in conversation: {str(e)}"

        return "I received the information but reached the maximum tool calls."

    async def read_resource(self, uri: str) -> str:
        """Try to read a resource from any connected server."""

        for server_name, server in self.servers.items():
            try:
                # 1. Attempt to get the resource here
                res = await server.read_resource(uri)

                # 2. If we get here, it worked! Return the result.
                return res

            except Exception:
                # 3. If it failed, just move to the next server
                continue

        # 4. If the loop finishes and we found nothing:
        return "Resource not found."

    async def read_prompt(self, prompt_name: str) -> List[Dict[str, str]]:
        """Find a prompt by name from any connected server."""
        for server_name, server in self.servers.items():
            try:
                # Correction: Use the wrapper name we defined in MCPServerConnection
                res = await server.read_prompt(prompt_name)
                return res
            except Exception:
                continue
        return []

    async def load_initial_context(self):
        await self.send_update("📥 Loading initial context (Parallel)...")

        # 1. Load version (keeping this simple/sequential as it's just one)
        try:
            res = await self.read_resource("config://version")
            if res:
                self.history.append({"role": "system", "content": res})
        except Exception:
            pass

        wanted_personas = [
            "browser_persona",
            # "code_doctor_persona",
            "sql_expert",
            "file_explorer_persona",
            "github_explorer_persona",
            "local_rag_persona",
            "code_wizard_persona",  # Added based on your server.py
        ]

        # 2. Define a helper to fetch prompts safely
        async def fetch_persona(name):
            try:
                # Try reading as a prompt first
                msgs = await self.read_prompt(name)
                if msgs:
                    return (name, msgs)

                # Fallback: Try reading as a resource (since your server.py uses @mcp.resource)
                # We assume the resource URI follows a pattern or matches the name
                res_text = await self.read_resource(f"config://{name}")
                if res_text and "Resource not found" not in res_text:
                    return (name, [{"role": "system", "content": res_text}])
            except Exception:
                pass
            return (name, None)

        # Start timer for persona loading
        start_time = time.time()

        # 3. Fetch all personas simultaneously
        tasks = [fetch_persona(name) for name in wanted_personas]
        results = await asyncio.gather(*tasks)

        # 4. Process results
        count = 0
        for name, msgs in results:
            if msgs:
                self.history.extend(msgs)
                count += 1

        end_time = time.time()
        duration = end_time - start_time

        if count > 0:
            await self.send_update(
                f"✅ Loaded {count} personas in parallel in {duration:.2f} seconds"
            )


def main():
    client = DeepSeekMCPClient()

    # Register our MCP servers with their actual commands
    client.add_server(
        "github_explorer", ["python", "-m", "servers.github_explorer.server"]
    )
    client.add_server("file_explorer", ["python", "-m", "servers.file_explorer.server"])
    # client.add_server("weather", ["python", "-m", "servers.weather_location.server"])
    client.add_server("sqlite", ["python", "-m", "servers.sqlite_explorer.server"])
    client.add_server(
        "browser_puppet", ["python", "-m", "servers.browser_puppet.server"]
    )
    client.add_server("local_rag", ["python", "-m", "servers.local_rag.server"])
    client.add_server("add", ["python", "-m", "servers.addition.server"])
    client.add_server("code_wizard", ["python", "-m", "servers.code_wizard.server"])
    client.add_server("code_doctor", "http://localhost:8000/sse")

    try:
        # Start servers with real MCP protocol
        if not client.start_servers():
            print("❌ Failed to start one or more servers. Exiting.")
            return

        print("\n" + "=" * 60)
        print("🤖 DEEPSEEK MCP CLIENT WITH REAL JSON-RPC PROTOCOL!")
        print("=" * 60)
        print("Now using actual MCP protocol for server communication")
        print("=" * 60)

        # # Test with real protocol
        # print("\n🧪 Testing real MCP protocol...")

        # # Test 1: Simple tool call
        # print("\n" + "─" * 50)
        # response = client.chat_with_tools("What's the weather in Tokyo?")
        # print(f"\n🧠 DeepSeek: {response}")
        # print("─" * 50)

        # # Test 2: GitHub tool call
        # print("\n" + "─" * 50)
        # response = client.chat_with_tools("Show me Microsoft's GitHub profile")
        # print(f"\n🧠 DeepSeek: {response}")
        # print("─" * 50)

        # Interactive chat
        print("\n💬 Entering interactive mode. Type 'quit' to exit.")
        while True:
            user_input = input("\n💬 You: ").strip()

            if user_input.lower() in ["quit", "exit", "bye"]:
                break

            if not user_input:
                continue

            print("\n" + "─" * 50)
            response = client.chat_with_tools(user_input)
            print(f"\n🧠 DeepSeek: {response}")
            print("─" * 50)

    except KeyboardInterrupt:
        print("\n\n👋 Goodbye!")
    except Exception as e:
        print(f"\n❌ Error: {e}")
    finally:
        client.stop_servers()


if __name__ == "__main__":
    main()
