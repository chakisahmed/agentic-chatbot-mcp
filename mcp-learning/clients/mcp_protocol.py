import asyncio
import logging
import contextlib
import traceback
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

# Import SSE client and Types
from mcp.client.sse import sse_client
from mcp.client.stdio import stdio_client
from mcp import ClientSession, StdioServerParameters, types

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("MCPProtocol")


@dataclass
class Tool:
    name: str
    description: str
    parameters: Dict[str, Any]


@dataclass
class ToolCallResult:
    success: bool
    content: str
    error: Optional[str] = None


class MCPServerConnection:
    def __init__(
        self,
        name: str,
        command_or_url,
        allowed_roots: List[str],
        sampling_callback=None,
    ):
        self.name = name
        self.tools: List[Tool] = []
        self.allowed_roots = allowed_roots
        self.sampling_callback = sampling_callback

        if isinstance(command_or_url, str) and command_or_url.startswith("http"):
            self.transport_type = "sse"
            self.url = command_or_url
            self.command = []
        else:
            self.transport_type = "stdio"
            self.url = ""
            if isinstance(command_or_url, list):
                self.command = command_or_url
            elif isinstance(command_or_url, str):
                import shlex

                self.command = shlex.split(command_or_url)

    @contextlib.asynccontextmanager
    async def _connect(self):
        """Context manager to handle both Stdio and SSE connections transparently."""
        if self.transport_type == "sse":
            logger.info(f"🌐 Connecting to {self.name} via SSE ({self.url})...")
            async with sse_client(self.url) as streams:
                yield streams
        else:
            params = StdioServerParameters(
                command=self.command[0],
                args=self.command[1:],
                env=None,
            )
            async with stdio_client(params) as streams:
                yield streams

    # ---------- Async Handlers ----------

    async def _print_progress_callback(
        progress: float, total: float | None, message: str | None
    ):
        if total is not None:
            percentage = (progress / total) * 100
            print(f"Progress: {progress}/{total} ({percentage:.1f}%)")
        else:
            print(f"Progress: {progress}")

    async def _log_handler(self, log_entry: Any):
        """Callback to print logs from the server."""
        # The SDK passes a single object (or dict) containing level and data

        # 1. robustly extract attributes whether it's a dict or Pydantic object
        if isinstance(log_entry, dict):
            level = log_entry.get("level", "info")
            data = log_entry.get("data", "")
        else:
            # It's likely a Pydantic model (types.LogMessage)
            level = getattr(log_entry, "level", "info")
            data = getattr(log_entry, "data", "")

        # 2. Map MCP log levels to icons
        icons = {
            "debug": "🐛",
            "info": "ℹ️",
            "notice": "🔔",
            "warning": "⚠️",
            "error": "❌",
        }
        icon = icons.get(str(level).lower(), "📝")

        print(f"  {icon} [{self.name}] {data}")

    async def _list_roots(self, cursor: Any = None) -> types.ListRootsResult:
        """Async handler for roots/list requests."""
        # Convert dicts to types.Root objects
        mcp_roots = [
            types.Root(uri=r["uri"], name=r["name"]) for r in self.allowed_roots
        ]
        return types.ListRootsResult(roots=mcp_roots)

    async def _discover_tools_async(self) -> None:
        try:
            async with self._connect() as (read, write):
                async with ClientSession(
                    read,
                    write,
                    list_roots_callback=self._list_roots,
                    sampling_callback=self.sampling_callback,
                    logging_callback=self._log_handler,
                ) as session:
                    await session.initialize()
                    tools_response = await session.list_tools()

                    discovered: List[Tool] = []
                    for t in tools_response.tools:
                        input_schema = t.inputSchema or {
                            "type": "object",
                            "properties": {},
                            "required": [],
                        }
                        discovered.append(
                            Tool(t.name, t.description or "", input_schema)
                        )

                    self.tools = discovered
                    logger.info(
                        f"✅ Discovered {len(self.tools)} tools from {self.name}"
                    )
        except Exception:
            # LOGGING FIX: This will print the full error trace!
            logger.exception(f"❌ Discovery failed for {self.name}")

    async def _call_tool_async(
        self, tool_name: str, arguments: Dict[str, Any]
    ) -> ToolCallResult:
        try:
            async with self._connect() as (read, write):
                async with ClientSession(
                    read,
                    write,
                    list_roots_callback=self._list_roots,
                    sampling_callback=self.sampling_callback,
                    logging_callback=self._log_handler,
                ) as session:
                    await session.initialize()
                    result = await session.call_tool(
                        tool_name,
                        arguments=arguments,
                        progress_callback=self._print_progress_callback,
                    )

                    text_parts = [
                        item.text for item in result.content if item.type == "text"
                    ]
                    return ToolCallResult(success=True, content="\n\n".join(text_parts))
        except Exception as e:
            logger.exception(f"Tool call failed for {tool_name}")
            return ToolCallResult(success=False, content="", error=str(e))

    async def _read_resource_async(self, uri: str) -> str:
        try:
            async with self._connect() as (read, write):
                async with ClientSession(
                    read,
                    write,
                    list_roots_callback=self._list_roots,
                    sampling_callback=self.sampling_callback,
                    logging_callback=self._log_handler,
                ) as session:
                    await session.initialize()
                    result = await session.read_resource(uri)
                    return result.contents[0].text
        except Exception as e:
            # FAIL LOUDLY: Raise the error so the client knows to skip this server
            # We use 'raise' without arguments to re-raise the active exception
            raise

    async def _read_prompt_async(self, prompt_name: str) -> List[Dict[str, Any]]:
        try:
            async with self._connect() as (read, write):
                async with ClientSession(
                    read,
                    write,
                    list_roots_callback=self._list_roots,
                    sampling_callback=self.sampling_callback,
                    logging_callback=self._log_handler,
                ) as session:
                    await session.initialize()
                    result = await session.get_prompt(prompt_name)
                    return [
                        {"role": m.role, "content": m.content.text}
                        for m in result.messages
                    ]
        except Exception:
            raise

    # ---------- Public Sync API ----------

    async def start(self) -> bool:
        try:
            await self._discover_tools_async()
            return True
        except Exception as e:
            logger.error("❌ MCP initialization error for %s: %s", self.name, e)
            return False

    def stop(self):
        pass

    async def call_tool(
        self, tool_name: str, arguments: Dict[str, Any]
    ) -> ToolCallResult:
        return await self._call_tool_async(tool_name, arguments)

    async def read_resource(self, uri: str) -> str:
        return await self._read_resource_async(uri)

    async def read_prompt(self, prompt_name: str) -> List[Dict[str, Any]]:
        return await self._read_prompt_async(prompt_name)

    def get_tools_for_openai(self) -> List[Dict[str, Any]]:
        openai_tools: List[Dict[str, Any]] = []
        for tool in self.tools:
            openai_tools.append(
                {
                    "type": "function",
                    "function": {
                        "name": tool.name,
                        "description": tool.description,
                        "parameters": tool.parameters,
                    },
                }
            )
        return openai_tools
