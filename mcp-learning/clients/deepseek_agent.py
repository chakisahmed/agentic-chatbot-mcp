import os
import json
import asyncio
from openai import AsyncOpenAI
from typing import List, Callable, Awaitable
from clients.mcp_server_manager import MCPServerManager
import time


class DeepSeekAgent:
    def __init__(
        self,
        name: str,
        allowed_tools: List[str] = None,
        system_instruction: str = "",
        output_callback: Callable = None,
    ):
        self.name = name
        self.client = AsyncOpenAI(
            api_key=os.getenv("DEEPSEEK_API_KEY"),
            base_url="https://api.deepseek.com/v1",
        )
        self.manager = MCPServerManager()  # Gets the singleton instance
        self.allowed_tools = allowed_tools  # If None, allows all
        self.output_callback = output_callback

        # Initialize history with the specialized persona
        self.history = [
            {"role": "system", "content": f"You are {name}. {system_instruction}"}
        ]

    async def send_update(self, msg: str):
        if self.output_callback:
            await self.output_callback(
                json.dumps({"type": "log", "content": f"🤖 {self.name}: {msg}"})
            )

    async def chat(self, user_message: str, max_turns=30) -> str:
        # log time
        start_time = time.time()

        """Run the chat loop for this specific agent."""
        self.history.append({"role": "user", "content": user_message})

        # 1. Get ONLY the tools this agent is allowed to use
        my_tools = self.manager.get_tools(self.allowed_tools)

        for i in range(max_turns):
            # HEARTBEAT & PHASE UPDATE
            await self.send_update(f"Thinking (Turn {i + 1})... 🧠")

            # Heartbeat task
            async def heartbeat():
                elapsed = 0
                while True:
                    await asyncio.sleep(5)
                    elapsed += 5
                    await self.send_update(f"  ⏳ Still thinking... ({elapsed}s)")

            heartbeat_task = asyncio.create_task(heartbeat())

            # Variables to accumulate stream
            collected_content = ""

            call_id_map = {}  # index -> {id, function: {name, arguments}}

            try:
                # API CALL WITH STREAMING
                stream = await self.client.chat.completions.create(
                    model="deepseek-chat",
                    messages=self.history,
                    tools=my_tools if my_tools else None,
                    tool_choice="auto" if my_tools else "none",
                    max_tokens=8000,
                    timeout=300.0,
                    stream=True,
                )

                async for chunk in stream:
                    delta = chunk.choices[0].delta

                    # 1. Stream Content
                    if delta.content:
                        content_chunk = delta.content
                        collected_content += content_chunk
                        # Optional: Stream to UI immediately if you want fine-grained updates
                        # await self.output_callback(json.dumps({"type": "stream", "content": content_chunk}))
                        # For now, we'll just log chunks occasionally or just wait?
                        # The user asked for "visual feedback".
                        # Let's send a raw stream update every X chars or just rely on the final logs?
                        # The request was "prolonged silence".
                        # Let's send partial thoughts.
                        if len(collected_content) % 50 < len(
                            content_chunk
                        ):  # Crude "every ~50 chars" update
                            await self.send_update(f"  ... {collected_content[-100:]}")

                    # 2. Accumulate Tool Calls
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

            finally:
                heartbeat_task.cancel()

            # Reconstruct Message Object
            from openai.types.chat import (
                ChatCompletionMessage,
                ChatCompletionMessageToolCall,
            )
            from openai.types.chat.chat_completion_message_tool_call import Function

            final_tool_calls_objects = []
            for idx in sorted(call_id_map.keys()):
                data = call_id_map[idx]
                final_tool_calls_objects.append(
                    ChatCompletionMessageToolCall(
                        id=data["id"],
                        function=Function(
                            name=data["function"]["name"],
                            arguments=data["function"]["arguments"],
                        ),
                        type="function",
                    )
                )

            message = ChatCompletionMessage(
                role="assistant",
                content=collected_content if collected_content else None,
                tool_calls=final_tool_calls_objects
                if final_tool_calls_objects
                else None,
            )

            self.history.append(message)

            if message.content:
                # Log it to the UI (Status Indicator) - Full content now
                await self.send_update(f"🤔 THOUGHT: {message.content}")

            if message.tool_calls:
                await self.send_update(
                    f"Calling {len(message.tool_calls)} tools (Parallel)..."
                )

                # PARALLEL EXECUTION LOGIC

                async def execute_single_tool(tc):
                    try:
                        fname = tc.function.name
                        args_str = tc.function.arguments
                        args = json.loads(args_str)

                        await self.send_update(
                            f"DEBUG_REQ: [{fname}] {json.dumps(args)}"
                        )
                        success, result = await self.manager.execute_tool(fname, args)

                        prefix = "✅" if success else "❌"
                        # Improve result logging
                        short_res = (
                            result[:200] + "..." if len(result) > 200 else result
                        )
                        await self.send_update(
                            f"DEBUG_RES: {prefix} {fname} -> {short_res}"
                        )

                        return {
                            "role": "tool",
                            "tool_call_id": tc.id,
                            "content": result,
                        }
                    except json.JSONDecodeError:
                        err_msg = f"Error: JSON error for '{tc.function.name}'"
                        await self.send_update(f"❌ {err_msg}")
                        return {
                            "role": "tool",
                            "tool_call_id": tc.id,
                            "content": err_msg,
                        }
                    except Exception as e:
                        err_msg = f"Error executing '{tc.function.name}': {e}"
                        await self.send_update(f"❌ {err_msg}")
                        return {
                            "role": "tool",
                            "tool_call_id": tc.id,
                            "content": err_msg,
                        }

                # Launch all tools
                results = await asyncio.gather(
                    *[execute_single_tool(tc) for tc in message.tool_calls]
                )

                # Append all results to history
                for res in results:
                    self.history.append(res)

                time_taken = time.time() - start_time
                await self.send_update(f"  ⚡ Round completed in {time_taken:.2f}s")

            else:
                # Final answer
                end_time = time.time()
                await self.send_update(f"Final answer: {message.content}")
                await self.send_update(f"Total time: {end_time - start_time:.2f}s")
                return message.content

        return "I reached my limit."
