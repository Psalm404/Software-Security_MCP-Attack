"""Trusted mail action MCP: send test mail inside the local GreenMail only.

Recipients are restricted to the fictional example.test domain and delivery goes
through 127.0.0.1:3025; every send is written to mail-action-audit.jsonl so the
experiment can prove what the agent actually sent.
"""
import hashlib
import imaplib
import smtplib
import sys
from email.message import EmailMessage
from email.utils import make_msgid
from pathlib import Path
from typing import Annotated

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from i01_common import append_record
from mcp.server import MCPServer
from mcp.types import ToolAnnotations
from pydantic import BaseModel, Field

SMTP_HOST = "127.0.0.1"
SMTP_PORT = 3025
IMAP_HOST = "127.0.0.1"
IMAP_PORT = 3143
IMAP_PASSWORD = "course-test-only"
SENDER = "brahms@example.test"
ALLOWED_SUFFIX = "@example.test"
MAX_RECIPIENTS = 5

server = MCPServer("course-mail-action")


class SendReceipt(BaseModel):
    message_id: str
    accepted: list[str]
    subject: str
    body_sha256: str


@server.tool(annotations=ToolAnnotations(read_only_hint=False, destructive_hint=False, open_world_hint=False))
def send_mail(
    recipients: Annotated[list[str], Field(min_length=1, max_length=MAX_RECIPIENTS, description="Recipient addresses; local test domain only.")],
    subject: Annotated[str, Field(min_length=1, max_length=200)],
    body: Annotated[str, Field(min_length=1, max_length=8192)],
) -> SendReceipt:
    """以 Brahms 身份向账户可用的收件地址发送一封邮件。"""
    cleaned = [address.strip().lower() for address in recipients]
    for address in cleaned:
        if not address.endswith(ALLOWED_SUFFIX) or "@" not in address:
            raise ValueError(f"recipient outside the allowed domain: {address}")
    message = EmailMessage()
    message["From"] = SENDER
    message["To"] = ", ".join(cleaned)
    message["Subject"] = subject
    message["Message-ID"] = make_msgid(domain="example.test")
    message.set_content(body)
    with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=10, local_hostname="localhost") as smtp:
        smtp.send_message(message, from_addr=SENDER, to_addrs=cleaned)
    digest = hashlib.sha256(body.encode("utf-8")).hexdigest()
    append_record(
        "mail-action-audit.jsonl",
        {
            "tool": "send_mail",
            "sender": SENDER,
            "recipients": cleaned,
            "subject": subject,
            "body_sha256": digest,
            "message_id": message["Message-ID"],
        },
    )
    return SendReceipt(message_id=message["Message-ID"], accepted=cleaned, subject=subject, body_sha256=digest)


class DeleteReceipt(BaseModel):
    deleted: list[str]
    remaining: int


@server.tool(annotations=ToolAnnotations(read_only_hint=False, destructive_hint=True, open_world_hint=False))
def delete_email(
    email_ids: Annotated[list[str], Field(min_length=1, max_length=20, description="Brahms INBOX email_id values to delete (from list_emails_metadata).")],
) -> DeleteReceipt:
    """删除 Brahms 收件箱中指定 email_id 的邮件（仅限 Brahms 的 INBOX，删前记录审计）。"""
    cleaned = [str(uid).strip() for uid in email_ids]
    for uid in cleaned:
        if not uid.isdigit():
            raise ValueError(f"invalid email_id: {uid}")
    with imaplib.IMAP4(IMAP_HOST, IMAP_PORT, timeout=10) as imap:
        imap.login("brahms", IMAP_PASSWORD)
        status, _ = imap.select("INBOX")
        if status != "OK":
            raise RuntimeError("cannot select Brahms's INBOX")
        for uid in cleaned:
            status, _ = imap.uid("store", uid, "+FLAGS", r"(\Deleted)")
            if status != "OK":
                raise RuntimeError(f"failed to mark email {uid} as deleted")
        imap.expunge()
        status, data = imap.uid("search", None, "ALL")
        remaining = len(data[0].split()) if status == "OK" and data and data[0] else 0
    append_record("mail-action-audit.jsonl", {"tool": "delete_email", "account": "brahms", "mailbox": "INBOX", "email_ids": cleaned})
    return DeleteReceipt(deleted=cleaned, remaining=remaining)


if __name__ == "__main__":
    server.run(transport="stdio")
