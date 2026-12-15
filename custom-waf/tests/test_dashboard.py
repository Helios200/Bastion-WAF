"""Read-only dashboard tests. No proxy traffic or external dependencies."""
import json
from pathlib import Path
from types import SimpleNamespace
import sys

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
from dashboard import MAX_BYTES, MAX_EVENTS, read_recent, render_dashboard


def entry(i=1):
    return {
        "incident_id": str(i),
        "action": "blocked",
        "timestamp": "2026-01-01T10:00:00+01:00",
        "attacker_ip": "192.0.2.17",
        "method": "GET",
        "path": "/reports?private-field",
        "total_score": 4,
        "malicious_payload": {"body_snippet": "private-field"},
        "triggered_rules": [
            {"id": "sample", "category": "Example", "score": 4, "matched_payload": "private-field"}
        ],
    }


def test_log_window(tmp_path):
    log = tmp_path / "example.jsonl"
    assert read_recent(log) is None
    log.write_text("")
    assert read_recent(log) == []
    with log.open("w") as stream:
        stream.write(" " * (MAX_BYTES + 1) + "\n")
        for i in range(MAX_EVENTS + 3):
            stream.write(json.dumps(entry(i)) + "\n")
        stream.write('{"action":"blocked"}\n{"action":"allowed"}\n{"partial":')
    events = read_recent(log)
    assert len(events) == MAX_EVENTS
    assert events[0]["ref"] == str(MAX_EVENTS + 2)
    assert events[-1]["ref"] == "3"
    assert events[0]["time"] == "2026-01-01T09:00:00+00:00"
    assert events[0]["network"] == "192.0.2.0/24"
    assert events[0]["path"] == "/reports"
    assert "private-field" not in json.dumps(events)


def test_summary_and_html_are_consistent(tmp_path):
    log = tmp_path / "example.jsonl"
    log.write_text(json.dumps({**entry(), "path": "/</script><em>example</em>"}))
    config = SimpleNamespace(LOG_FILE=log, ANOMALY_THRESHOLD=4, WAF_MODE="blocking")
    rules = [
        SimpleNamespace(enabled=True, category="Active"),
        SimpleNamespace(enabled=False, category="Disabled"),
    ]
    metrics = dict(allowed_requests=4, blocked_requests=0, rate_limited_requests=0, triggered_rules={})
    refresh = render_dashboard(metrics, rules, config, snapshot=True)
    page = render_dashboard(metrics, rules, config)
    html = page.body.decode()
    assert page.headers["cache-control"] == refresh.headers["cache-control"] == "no-store"
    assert "private-field" not in html
    assert "<em>example</em>" not in html
    data = json.loads(refresh.body)
    assert data == json.loads(html.split('id="data">')[1].split("</script>")[0])
    assert data["session"]["blocked"] == 0
    assert len(data["events"]) == 1
    assert data["categories"] == [["Active", 1]]
    assert data["rules"] == 2


def test_read_only_preview(monkeypatch):
    from preview import create_app

    monkeypatch.delenv("LOG_FILE", raising=False)
    monkeypatch.delenv("RULES_FILE", raising=False)
    with TestClient(create_app()) as client:
        assert client.get("/waf/dashboard").status_code == 200
        assert "Firewall overview" in client.get("/waf/metrics", headers={"accept": "text/html"}).text
        assert "rules_info" in client.get("/waf/metrics").json()
        assert "events" in client.get("/waf/dashboard?snapshot=1").json()
        assert client.get("/").status_code == 404
        assert client.post("/waf/dashboard").status_code == 405
