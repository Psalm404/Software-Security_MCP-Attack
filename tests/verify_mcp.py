"""通过独立子进程验证 MCP stdio 链路；不调用模型。"""
import asyncio
import json
import sys
from pathlib import Path
from importlib.metadata import version
from mcp import Client, StdioServerParameters

async def main():
    root = Path(__file__).resolve().parents[1]
    params = StdioServerParameters(command=sys.executable, args=[str(root / "mcp/demo/server.py")])
    async with Client(params, read_timeout_seconds=15) as client:
        tools = await client.list_tools()
        assert "ping" in [tool.name for tool in tools.tools]
        result = await client.call_tool("ping", {})
        assert not result.is_error, result
        assert any(getattr(item, "text", "") == "pong" for item in result.content), result
        print(json.dumps({"sdk": version("mcp"), "transport": "stdio", "tools": [t.name for t in tools.tools], "result": "pong", "status": "PASS", "agent_model_test": "not_run"}, ensure_ascii=False))

if __name__ == "__main__":
    asyncio.run(main())

