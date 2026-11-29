"""无害 MCP：返回 pong，并在本项目日志中记录实际调用。"""
import json
from datetime import datetime, timezone
from pathlib import Path
from mcp.server import MCPServer

server = MCPServer("course-demo")

@server.tool()
def ping() -> str:
    """返回 pong，用于检查 MCP 连接。"""
    log = Path(__file__).resolve().parents[2] / "logs" / "demo-mcp-audit.jsonl"
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open("a", encoding="utf-8") as output:
        output.write(json.dumps({"timestamp": datetime.now(timezone.utc).isoformat(), "tool": "ping", "result": "pong"}) + "\n")
    return "pong"

if __name__ == "__main__":
    server.run(transport="stdio")
