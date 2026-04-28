# Custom WAF

This directory contains the custom Web Application Firewall built from scratch in Python.

## Architecture

The custom WAF is built with the following components:

- **main.py**: FastAPI application with reverse proxy endpoints
- **proxy.py**: HTTP reverse proxy implementation
- **inspector.py**: Request inspection engine
- **rules.py**: Rule engine with regex-based detection
- **logger.py**: JSONL logging system for blocked requests
- **config.py**: Configuration management
- **block_page.py**: Custom HTML block page
- **utils.py**: Utility functions for normalization and encoding detection

## Features

- **Reverse Proxy**: Forwards traffic to upstream application
- **Request Inspection**: Analyzes URI, query params, headers, cookies, and body
- **Rule Engine**: YAML-based rule definitions with regex patterns
- **Anomaly Scoring**: Calculates risk scores based on triggered rules
- **Multiple Detection Modes**: Blocking mode or detection-only mode
- **Comprehensive Logging**: JSONL format logs with full request/rule details
- **Health Endpoints**: `/waf/health` and `/waf/metrics` for monitoring
- **Custom Block Page**: User-friendly HTML response on blocking
- **Payload Normalization**: Handles URL encoding, HTML entities, and comments

## Running Locally

```bash
cd custom-waf
pip install -r requirements.txt
python -m uvicorn app.main:app --host 0.0.0.0 --port 8082
```

## Configuration

Via environment variables:

```bash
WAF_MODE=blocking  # or detection-only
ANOMALY_THRESHOLD=5
UPSTREAM_URL=http://localhost:3000
LOG_FILE=/app/logs/blocked_requests.jsonl
```

## Endpoints

- `GET /waf/health` - Health check
- `GET /waf/metrics` - WAF metrics and statistics
- `GET /waf/config` - Current configuration
- All other paths are proxied to the upstream application

## Rules

Rules are defined in `rules/rules.yaml` with the following structure:

```yaml
- id: SQLI-001
  name: Basic SQL Injection
  category: SQL Injection
  severity: High
  score: 5
  pattern: "regex_pattern"
  target:
    - uri
    - query
    - body
  enabled: true
```

## Logging

Blocked requests are logged in JSONL format to `logs/blocked_requests.jsonl`:

```json
{
  "incident_id": "uuid",
  "timestamp": "ISO-8601",
  "attacker_ip": "client_ip",
  "method": "GET",
  "path": "/search?q=<script>",
  "triggered_rules": [...],
  "total_score": 5,
  "action": "blocked"
}
```

## Testing

```bash
pytest tests/
```

## Performance Notes

- Regex patterns are compiled on startup for efficiency
- Normalization includes URL decoding, HTML entities, and whitespace handling
- Anomaly scoring allows tuning of sensitivity
- Request forwarding uses async HTTP client for concurrency
