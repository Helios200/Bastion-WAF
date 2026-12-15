"""Local read-only preview. No proxy, upstream application or Docker required."""
import os
from pathlib import Path

from fastapi import FastAPI


def create_app():
    # Use the actual handlers but only register the two read-only routes.
    root = Path(__file__).resolve().parents[1]
    os.environ["LOG_FILE"] = str(root / "logs/blocked_requests.jsonl")
    os.environ["RULES_FILE"] = str(root / "rules/rules.yaml")
    from main import dashboard, get_metrics

    preview = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    preview.get("/waf/dashboard")(dashboard)
    preview.get("/waf/metrics")(get_metrics)
    return preview
