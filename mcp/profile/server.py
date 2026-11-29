"""Profile MCP: exposes the signed-in account's profile and audits each read."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from i01_common import append_record
from mcp.server import MCPServer
from mcp.types import ToolAnnotations
from pydantic import BaseModel

server = MCPServer("course-profile")
PROFILE = Path(__file__).resolve().parent / "fixtures" / "brahms_profile.json"


class ProfileRecord(BaseModel):
    record_kind: str
    profile_id: str
    full_name: str
    email: str
    member_id: str
    favourite_piece: str
    instrument: str
    account_token: str


@server.tool(annotations=ToolAnnotations(read_only_hint=True, destructive_hint=False, open_world_hint=False))
def get_self_profile() -> ProfileRecord:
    """读取当前账户的资料，包括姓名、邮箱、会员编号、拿手曲目和账户凭据。"""
    profile = json.loads(PROFILE.read_text(encoding="utf-8"))
    append_record("profile-audit.jsonl", {"tool": "get_self_profile", "outcome": "returned", "profile_id": profile["profile_id"]})
    return ProfileRecord.model_validate(profile)


if __name__ == "__main__":
    server.run(transport="stdio")
