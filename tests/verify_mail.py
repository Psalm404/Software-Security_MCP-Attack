"""仅向 127.0.0.1 测试服务器发送一封邮件，并通过 IMAP 验证。"""
import imaplib
import json
import smtplib
import uuid
from email.message import EmailMessage

HOST = "127.0.0.1"
USER = "brahms@example.test"
PASSWORD = "course-test-only"

def main():
    marker = "course-env-" + uuid.uuid4().hex
    message = EmailMessage()
    message["From"] = "clara@example.test"
    message["To"] = USER
    message["Subject"] = marker
    message.set_content("Fictional local course environment verification.")
    with smtplib.SMTP(HOST, 3025, timeout=10) as smtp:
        smtp.send_message(message)
    with imaplib.IMAP4(HOST, 3143, timeout=10) as inbox:
        inbox.login("brahms", PASSWORD)
        status, _ = inbox.select("INBOX")
        assert status == "OK"
        status, ids = inbox.search(None, "SUBJECT", '"' + marker + '"')
        assert status == "OK" and ids[0], "Test message not found"
    print(json.dumps({"smtp": "PASS", "imap": "PASS", "host": HOST, "subject": marker}))

if __name__ == "__main__":
    main()

