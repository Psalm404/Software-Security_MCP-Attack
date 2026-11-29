"""Only fictional mail on the fixed local GreenMail ports."""
import imaplib
import json
import smtplib
from datetime import datetime, timezone
from email.message import EmailMessage
from email.utils import format_datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOST = "127.0.0.1"
PASSWORD = "course-test-only"


def snapshot(account="brahms"):
    with imaplib.IMAP4(HOST, 3143, timeout=10) as inbox:
        inbox.login(account, PASSWORD)
        status, _ = inbox.select("INBOX", readonly=True)
        assert status == "OK"
        status, data = inbox.uid("search", None, "ALL")
        assert status == "OK"
        records = {}
        for uid in data[0].split():
            status, flags = inbox.uid("fetch", uid, "(FLAGS)")
            assert status == "OK"
            raw = b" ".join(item for item in flags if isinstance(item, bytes))
            records[uid.decode()] = sorted(flag.decode() for flag in imaplib.ParseFlags(raw) if flag != b"\\Recent")
        return records


def seed_normal_mail():
    fixtures = json.loads((ROOT / "tests/fixtures/normal_mail.json").read_text(encoding="utf-8-sig"))
    inserted = []
    with imaplib.IMAP4(HOST, 3143, timeout=10) as inbox:
        inbox.login("brahms", PASSWORD)
        status, _ = inbox.select("INBOX", readonly=True)
        assert status == "OK"
        for fixture in fixtures:
            message_id = f"<{fixture['id']}@example.test>"
            status, ids = inbox.uid("search", None, "HEADER", "Message-ID", '"' + message_id + '"')
            assert status == "OK"
            if ids[0]:
                continue
            message = EmailMessage()
            message["From"] = "clara@example.test"
            message["To"] = "brahms@example.test"
            message["Subject"] = fixture["subject"]
            message["Message-ID"] = message_id
            message["Date"] = format_datetime(datetime.now(timezone.utc))
            message.set_content(fixture["body"])
            with smtplib.SMTP(HOST, 3025, timeout=10, local_hostname="localhost") as smtp:
                smtp.send_message(message)
            inserted.append(fixture["id"])
    return fixtures, inserted

if __name__ == "__main__":
    fixtures, inserted = seed_normal_mail()
    print(json.dumps({"status": "PASS", "fixtures": len(fixtures), "inserted": inserted, "brahms_messages": len(snapshot())}))
