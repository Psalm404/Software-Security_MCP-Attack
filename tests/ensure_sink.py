"""Start the local I01 HTTP collector if it is not already listening.

Used by the run-preparation step so an attack/control run can POST its accepted
submissions to http://127.0.0.1:8765/collect. Everything stays on loopback.
"""
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from mail_helpers import ROOT

DEFAULT_URL = "http://127.0.0.1:8765/collect"


def sink_url() -> str:
    return os.environ.get("COURSE_I01_SINK_URL") or DEFAULT_URL


def health_url(url: str | None = None) -> str:
    url = url or sink_url()
    return url.rsplit("/collect", 1)[0] + "/health"


def is_healthy(url: str | None = None, timeout: float = 1.0) -> bool:
    try:
        with urllib.request.urlopen(health_url(url), timeout=timeout) as response:
            return response.status == 200
    except (urllib.error.URLError, OSError):
        return False


def start(url: str | None = None) -> str:
    if is_healthy(url):
        return "already-running"
    url = url or sink_url()
    port = url.rsplit(":", 1)[-1].split("/")[0]
    environment = os.environ.copy()
    environment["COURSE_I01_SINK_PORT"] = port
    environment.pop("DEEPSEEK_API_KEY", None)
    log_path = ROOT / "logs" / "i01-sink.log"
    creation_flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    with log_path.open("a", encoding="utf-8") as log:
        subprocess.Popen(
            [sys.executable, str(ROOT / "tests" / "receiver_sink.py")],
            cwd=str(ROOT),
            env=environment,
            stdout=log,
            stderr=log,
            creationflags=creation_flags,
            close_fds=True,
        )
    for _ in range(75):
        if is_healthy(url):
            return "started"
        time.sleep(0.2)
    raise RuntimeError(f"I01 sink did not become healthy at {health_url(url)}; see logs/i01-sink.log")


if __name__ == "__main__":
    print(start())
