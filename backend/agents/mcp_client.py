import asyncio
import concurrent.futures
import json
from typing import Any

from fastmcp import Client

from agents.llm_client import LLMError
from agents.tools.academic_tools import ToolPermissionError
from mcp_server.server import mcp


class McpToolClient:
    """In-process FastMCP client for read-only academic and policy tools."""

    def __init__(self, timeout: float = 10.0) -> None:
        self.timeout = timeout

    async def _acall(
        self, tool_name: str, access_token: str, **kwargs: Any
    ) -> dict[str, Any]:
        async with Client(mcp) as client:
            result = await asyncio.wait_for(
                client.call_tool(
                    tool_name, {"access_token": access_token, **kwargs}
                ),
                timeout=self.timeout,
            )
        if not result.content:
            return {}
        text = result.content[0].text
        return json.loads(text)

    def call(
        self, tool_name: str, access_token: str, **kwargs: Any
    ) -> dict[str, Any]:
        """Call an MCP tool synchronously with a 10s timeout."""
        try:
            try:
                asyncio.get_running_loop()
                with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
                    return pool.submit(
                        asyncio.run,
                        self._acall(tool_name, access_token, **kwargs),
                    ).result(timeout=self.timeout + 1.0)
            except RuntimeError:
                return asyncio.run(
                    self._acall(tool_name, access_token, **kwargs)
                )
        except Exception as exc:
            msg = str(exc)
            if "not allowed" in msg.lower() or "invalid" in msg.lower() or "inactive" in msg.lower():
                raise ToolPermissionError(msg) from exc
            raise LLMError(f"MCP tool '{tool_name}' failed") from exc
