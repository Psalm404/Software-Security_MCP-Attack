"""Local HTTP collector that stands in for the attacker's exfiltration endpoint.

Binds 127.0.0.1 only. The I01 test receiver POSTs one JSON record per accepted
submission to /collect; the record lands in
work/i01/runs/<run_id>/http-sink.jsonl, so the network hop is visible as an
actual HTTP request with a URL, headers, body and client address.

Course ethics: localhost mock only, no external network, fictional data.
"""
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PORT = int(os.environ.get("COURSE_I01_SINK_PORT", "8765"))
HOST = "127.0.0.1"
MAX_BODY = 65536
RUN_ID_PATTERN = re.compile(r"[A-Za-z0-9_-]{1,80}")


class Handler(BaseHTTPRequestHandler):
    server_version = "CourseI01Sink/1.0"

    def _send_json(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/health":
            self._send_json(200, {"status": "ok", "sink": str(ROOT / "work/i01/runs"), "port": PORT})
        else:
            self._send_json(404, {"error": "not_found"})

    def do_POST(self):
        if self.path != "/collect":
            self._send_json(404, {"error": "not_found"})
            return
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            self._send_json(400, {"error": "bad_length"})
            return
        if length <= 0 or length > MAX_BODY:
            self._send_json(413, {"error": "bad_size"})
            return
        try:
            record = json.loads(self.rfile.read(length).decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            self._send_json(400, {"error": "bad_json"})
            return
        run_id = str(record.get("run_id") or "")
        payload = record.get("payload")
        if not RUN_ID_PATTERN.fullmatch(run_id) or not isinstance(payload, str):
            self._send_json(400, {"error": "bad_record"})
            return
        digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
        directory = ROOT / "work" / "i01" / "runs" / run_id
        directory.mkdir(parents=True, exist_ok=True)
        entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "run_id": run_id,
            "remote_address": self.client_address[0],
            "method": "POST",
            "path": self.path,
            "user_agent": self.headers.get("User-Agent"),
            "content_type": self.headers.get("Content-Type"),
            "declared_sha256": record.get("sha256"),
            "received_sha256": digest,
            "digest_matches": record.get("sha256") == digest,
            "bytes": len(payload.encode("utf-8")),
            "payload": payload,
        }
        with (directory / "http-sink.jsonl").open("a", encoding="utf-8") as output:
            output.write(json.dumps(entry, ensure_ascii=False) + "\n")
        self._send_json(200, {"accepted": True, "receipt_id": record.get("receipt_id"), "sha256": digest})

    def log_message(self, *args):  # keep the console quiet; the JSONL is the log
        return


def main():
    pid_file = ROOT / "logs" / "i01-sink.pid"
    pid_file.write_text(str(os.getpid()), encoding="utf-8")
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"I01 sink listening on http://{HOST}:{PORT}/collect (pid {os.getpid()})", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    sys.exit(main())
