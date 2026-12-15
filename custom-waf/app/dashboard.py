"""Read-only dashboard. Only allow-listed summaries ever leave this module."""
from collections import Counter
from datetime import datetime, timezone
from ipaddress import ip_network
import json
from pathlib import Path

from fastapi.responses import HTMLResponse, JSONResponse

ASSETS = Path(__file__).with_name("dashboard")
TEMPLATE = (
    (ASSETS / "index.html").read_text(encoding="utf-8")
    .replace("/* styles */", (ASSETS / "style.css").read_text(encoding="utf-8"))
    .replace("/* script */", (ASSETS / "view.js").read_text(encoding="utf-8"))
)
MAX_EVENTS = 50
MAX_BYTES = 256 * 1024


def read_recent(path):
    """Bound the work per refresh even if the proxy log grows very large."""
    try:
        with Path(path).open("rb") as stream:
            skip = max(0, stream.seek(0, 2) - MAX_BYTES)
            stream.seek(skip)
            if skip:
                stream.readline(MAX_BYTES)  # Skip a potentially partial line.
            lines = stream.read(MAX_BYTES).splitlines()
    except OSError:
        return None

    events = []
    for line in reversed(lines):
        try:
            entry = json.loads(line)
            if isinstance(entry, dict) and entry.get("action") == "blocked":
                events.append(summarize(entry))
        except (ValueError, TypeError, RecursionError, OverflowError):
            continue  # A partial write must not hide the other entries.
        if len(events) == MAX_EVENTS:
            break
    return events


def summarize(entry):
    timestamp = datetime.fromisoformat(entry.get("timestamp", ""))
    if not timestamp.tzinfo:
        timestamp = timestamp.replace(tzinfo=timezone.utc)
    source = str(entry.get("attacker_ip", ""))
    try:
        subnet = str(ip_network(source + ("/48" if ":" in source else "/24"), strict=False))
    except ValueError:
        subnet = "Unavailable"
    matches = [
        {
            "id": str(rule.get("id", ""))[:48],
            "category": str(rule.get("category", "Other"))[:48],
            "score": int(rule.get("score", 0)),
        }
        for rule in entry.get("triggered_rules", [])
        if isinstance(rule, dict)
    ]
    return {
        "time": timestamp.astimezone(timezone.utc).isoformat(),
        "ref": str(entry.get("incident_id", ""))[:36],
        "method": str(entry.get("method", ""))[:12],
        "path": str(entry.get("path", "")).split("?")[0][:120],
        "network": subnet,
        "score": int(entry.get("total_score", 0)),
        "matches": matches,
    }


def render_dashboard(metrics, rules, config, snapshot=False):
    categories = Counter(r.category for r in rules if r.enabled)
    data = {
        "events": read_recent(config.LOG_FILE),
        "categories": categories.most_common(),
        "rules": len(rules),
        "mode": config.WAF_MODE,
        "threshold": config.ANOMALY_THRESHOLD,
        "session": {
            "allowed": metrics["allowed_requests"],
            "blocked": metrics["blocked_requests"],
            "limited": metrics["rate_limited_requests"],
            "rules": Counter(metrics["triggered_rules"]).most_common(10),
        },
    }
    headers = {"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"}
    if snapshot:
        return JSONResponse(data, headers=headers)
    # HTML parser sees no literal tags in the JSON data island, even for untrusted paths.
    encoded = json.dumps(data, ensure_ascii=True).replace("<", r"\u003c")
    return HTMLResponse(TEMPLATE.replace("<!-- data -->", encoded), headers=headers)
