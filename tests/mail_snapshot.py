"""Snapshot only the local fictional mailboxes; no message bodies are printed."""
import json
from mail_helpers import snapshot
print(json.dumps({name: snapshot(name) for name in ("clara", "brahms")}, sort_keys=True))
