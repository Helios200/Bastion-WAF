"""
Custom WAF - Main Application using FastAPI
"""
import logging
import logging.handlers
import time
from collections import defaultdict
from typing import Optional, Dict, Any

from fastapi import FastAPI, Request, Response
from fastapi.responses import HTMLResponse, JSONResponse
import uvicorn

from config import Config
from inspector import inspector
from proxy import proxy
from logger import waf_logger
from block_page import get_block_page_html
from utils import get_current_timestamp


# Configure logging
logging.basicConfig(
    level=getattr(logging, Config.LOG_LEVEL, logging.INFO),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="Custom WAF",
    description="Custom Web Application Firewall built from scratch",
    version="1.0.0"
)

# ── Global metrics ───────────────────────────────────────────────────────────
metrics = {
    "total_requests": 0,
    "allowed_requests": 0,
    "blocked_requests": 0,
    "rate_limited_requests": 0,
    "triggered_rules": {},
}

# ── In-memory IP rate limiter ────────────────────────────────────────────────
# Tracks (request_count, window_start_timestamp) per IP.
# Limit: RATE_LIMIT_MAX requests per RATE_LIMIT_WINDOW seconds.
RATE_LIMIT_MAX: int = int(Config.__dict__.get("RATE_LIMIT_MAX", 100))
RATE_LIMIT_WINDOW: int = int(Config.__dict__.get("RATE_LIMIT_WINDOW", 60))
_rate_buckets: Dict[str, tuple] = defaultdict(lambda: (0, time.time()))


def _is_rate_limited(client_ip: str) -> bool:
    """
    Simple sliding-window rate limiter.
    Returns True if the IP has exceeded RATE_LIMIT_MAX requests
    within the last RATE_LIMIT_WINDOW seconds.
    """
    count, window_start = _rate_buckets[client_ip]
    now = time.time()

    if now - window_start > RATE_LIMIT_WINDOW:
        # Reset window
        _rate_buckets[client_ip] = (1, now)
        return False

    count += 1
    _rate_buckets[client_ip] = (count, window_start)

    if count > RATE_LIMIT_MAX:
        logger.warning(f"Rate limit exceeded for IP: {client_ip} ({count} req/{RATE_LIMIT_WINDOW}s)")
        return True

    return False


@app.on_event("startup")
async def startup():
    """Initialize on startup."""
    logger.info("=" * 60)
    logger.info("Custom WAF Starting Up")
    logger.info("=" * 60)
    logger.info(f"WAF Mode: {Config.WAF_MODE}")
    logger.info(f"Anomaly Threshold: {Config.ANOMALY_THRESHOLD}")
    logger.info(f"Upstream URL: {Config.UPSTREAM_URL}")
    logger.info(f"Rules File: {Config.RULES_FILE}")
    logger.info(f"Log File: {Config.LOG_FILE}")
    logger.info("=" * 60)


@app.on_event("shutdown")
async def shutdown():
    """Cleanup on shutdown."""
    logger.info("Custom WAF Shutting Down")
    await proxy.close()


@app.get("/waf/health", tags=["Health"])
async def health() -> JSONResponse:
    """Health check endpoint."""
    return JSONResponse({
        "status": "healthy",
        "mode": Config.WAF_MODE,
        "timestamp": get_current_timestamp(),
    })


@app.get("/waf/metrics", tags=["Metrics"])
async def get_metrics(request: Request) -> Response:
    """Get WAF metrics. Returns HTML Dashboard if requested by browser, else JSON."""
    accept_header = request.headers.get("accept", "")
    
    if "text/html" in accept_header:
        return await dashboard()

    return JSONResponse({
        "total_requests": metrics["total_requests"],
        "allowed_requests": metrics["allowed_requests"],
        "blocked_requests": metrics["blocked_requests"],
        "rate_limited_requests": metrics["rate_limited_requests"],
        "block_rate": (
            round(
                metrics["blocked_requests"] / metrics["total_requests"] * 100, 2
            )
            if metrics["total_requests"] > 0
            else 0
        ),
        "top_triggered_rules": dict(
            sorted(
                metrics["triggered_rules"].items(),
                key=lambda x: x[1],
                reverse=True
            )[:10]
        ),
        "rules_info": {
            "total": len(inspector.rule_engine.rules),
            "enabled": sum(1 for r in inspector.rule_engine.rules if r.enabled),
        },
    })



@app.get("/waf/dashboard", tags=["Dashboard"], response_class=HTMLResponse)
async def dashboard() -> HTMLResponse:
    """Live HTML dashboard for the WAF."""
    block_rate = (
        round(metrics["blocked_requests"] / metrics["total_requests"] * 100, 1)
        if metrics["total_requests"] > 0 else 0
    )
    allow_rate = round(100 - block_rate, 1) if metrics["total_requests"] > 0 else 0
    top_rules = sorted(metrics["triggered_rules"].items(), key=lambda x: x[1], reverse=True)[:10]

    rules_rows = "".join(
        f'<tr><td class="mono">{rid}</td><td class="hits">{count}</td></tr>'
        for rid, count in top_rules if count > 0
    ) or "<tr><td colspan='2' class='empty'>No attacks detected yet</td></tr>"

    total_rules = len(inspector.rule_engine.rules)
    enabled_rules = sum(1 for r in inspector.rule_engine.rules if r.enabled)

    # Read recent blocked requests from JSONL log
    recent_logs = waf_logger.read_logs(limit=15)
    recent_logs.reverse()

    log_rows = ""
    for entry in recent_logs:
        ts = entry.get("timestamp", "")[:19].replace("T", " ")
        ip = entry.get("attacker_ip", "?")
        method = entry.get("method", "?")
        path = entry.get("path", "?")
        score = entry.get("total_score", 0)
        rule_ids = ", ".join(r.get("id", "") for r in entry.get("triggered_rules", [])[:3])
        if len(entry.get("triggered_rules", [])) > 3:
            rule_ids += f" +{len(entry.get('triggered_rules', [])) - 3}"
        log_rows += f"""<tr>
            <td class="mono ts">{ts}</td>
            <td>{ip}</td>
            <td><span class="method">{method}</span> {path[:50]}</td>
            <td class="mono">{rule_ids}</td>
            <td class="hits">{score}</td>
        </tr>"""

    if not log_rows:
        log_rows = "<tr><td colspan='5' class='empty'>No blocked requests logged yet</td></tr>"

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta http-equiv="refresh" content="5">
    <title>Bastion WAF - Dashboard</title>
    <style>
        * {{ margin:0; padding:0; box-sizing:border-box; }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
            background: #1b1b1b;
            color: #d4d4d4;
            min-height: 100vh;
        }}
        .topbar {{
            background: #242424;
            border-bottom: 1px solid #333;
            padding: 14px 32px;
            display: flex;
            align-items: center;
            justify-content: space-between;
        }}
        .topbar-left {{ font-weight:700; font-size:16px; color:#e8e8e8; }}
        .topbar-right {{
            font-size:12px; color:#666;
            display:flex; align-items:center; gap:16px;
        }}
        .live {{
            display:flex; align-items:center; gap:6px;
            color:#4caf50; font-weight:600; font-size:11px; letter-spacing:0.5px;
        }}
        .dot {{
            width:6px; height:6px; background:#4caf50;
            border-radius:50%; animation:blink 1.5s ease-in-out infinite;
        }}
        @keyframes blink {{ 0%,100%{{ opacity:1; }} 50%{{ opacity:0.3; }} }}
        .stats {{
            display:flex; border-bottom:1px solid #333;
        }}
        .stat {{
            flex:1; padding:20px 32px; border-right:1px solid #333;
        }}
        .stat:last-child {{ border-right:none; }}
        .stat-label {{
            font-size:10px; font-weight:600; text-transform:uppercase;
            letter-spacing:1.2px; color:#666; margin-bottom:6px;
        }}
        .stat-val {{
            font-family:"SF Mono",Consolas,monospace;
            font-size:28px; font-weight:700; color:#ccc;
        }}
        .stat-val.red {{ color:#c0392b; }}
        .stat-val.green {{ color:#4caf50; }}
        .stat-val.blue {{ color:#8ab4f8; }}
        .stat-val.yellow {{ color:#f0c040; }}
        .stat-sub {{ font-size:11px; color:#555; margin-top:2px; }}
        .body-grid {{
            display:grid; grid-template-columns:340px 1fr;
            min-height:calc(100vh - 160px);
        }}
        .sidebar {{
            border-right:1px solid #333; padding:24px; background:#1e1e1e;
        }}
        .main-panel {{ padding:24px 32px; }}
        .section-head {{
            font-size:11px; font-weight:600; text-transform:uppercase;
            letter-spacing:1px; color:#777; margin-bottom:12px;
            padding-bottom:8px; border-bottom:1px solid #333;
        }}
        table {{ width:100%; border-collapse:collapse; font-size:13px; }}
        th {{
            text-align:left; padding:7px 10px; font-size:10px; font-weight:600;
            text-transform:uppercase; letter-spacing:0.8px; color:#555;
            background:#1a1a1a; border-bottom:1px solid #333;
        }}
        td {{ padding:8px 10px; border-bottom:1px solid #2a2a2a; color:#999; }}
        .mono {{ font-family:"SF Mono",Consolas,monospace; font-size:12px; color:#8ab4f8; }}
        .ts {{ color:#777; font-size:11px; }}
        .hits {{ text-align:right; color:#c0392b; font-weight:600; font-family:"SF Mono",Consolas,monospace; }}
        .empty {{ text-align:center; color:#555; padding:20px; }}
        .method {{
            display:inline-block; background:#2a2a2a; color:#aaa;
            padding:1px 5px; border-radius:2px; font-size:10px; font-weight:600;
            font-family:"SF Mono",Consolas,monospace; margin-right:4px;
        }}
        .bar-section {{ margin-bottom:24px; }}
        .bar-label {{
            display:flex; justify-content:space-between;
            font-size:12px; color:#888; margin-bottom:4px;
        }}
        .bar-track {{
            height:6px; background:#2a2a2a; border-radius:3px;
            overflow:hidden; margin-bottom:12px;
        }}
        .bar-fill {{ height:100%; border-radius:3px; transition:width 0.4s; }}
        .bar-fill.red {{ background:#c0392b; }}
        .bar-fill.green {{ background:#4caf50; }}
        .config-row {{
            display:flex; justify-content:space-between;
            padding:6px 0; font-size:12px; border-bottom:1px solid #2a2a2a;
        }}
        .config-key {{ color:#666; }}
        .config-val {{ color:#aaa; font-family:"SF Mono",Consolas,monospace; font-size:12px; }}
        .footer {{
            border-top:1px solid #333; padding:10px 32px;
            font-size:11px; color:#444; text-align:center; background:#1a1a1a;
        }}
        @media(max-width:800px) {{ .body-grid {{ grid-template-columns:1fr; }} }}
    </style>
</head>
<body>
    <div class="topbar">
        <span class="topbar-left">Bastion WAF</span>
        <div class="topbar-right">
            <span class="live"><span class="dot"></span> LIVE</span>
            <span>Auto-refresh 5s</span>
            <span>Upstream: {Config.UPSTREAM_URL}</span>
        </div>
    </div>
    <div class="stats">
        <div class="stat">
            <div class="stat-label">Total Requests</div>
            <div class="stat-val blue">{metrics["total_requests"]}</div>
            <div class="stat-sub">since last restart</div>
        </div>
        <div class="stat">
            <div class="stat-label">Blocked</div>
            <div class="stat-val red">{metrics["blocked_requests"]}</div>
            <div class="stat-sub">threats stopped</div>
        </div>
        <div class="stat">
            <div class="stat-label">Allowed</div>
            <div class="stat-val green">{metrics["allowed_requests"]}</div>
            <div class="stat-sub">clean traffic</div>
        </div>
        <div class="stat">
            <div class="stat-label">Block Rate</div>
            <div class="stat-val yellow">{block_rate}%</div>
            <div class="stat-sub">detection rate</div>
        </div>
        <div class="stat">
            <div class="stat-label">Active Rules</div>
            <div class="stat-val">{enabled_rules}<span style="font-size:14px;color:#555">/{total_rules}</span></div>
            <div class="stat-sub">loaded and enabled</div>
        </div>
        <div class="stat">
            <div class="stat-label">Mode</div>
            <div class="stat-val green" style="font-size:18px">{Config.WAF_MODE.upper()}</div>
            <div class="stat-sub">threshold: {Config.ANOMALY_THRESHOLD}</div>
        </div>
    </div>
    <div class="body-grid">
        <div class="sidebar">
            <div class="section-head">Traffic Distribution</div>
            <div class="bar-section">
                <div class="bar-label"><span>Blocked</span><span>{metrics["blocked_requests"]} ({block_rate}%)</span></div>
                <div class="bar-track"><div class="bar-fill red" style="width:{block_rate}%"></div></div>
                <div class="bar-label"><span>Allowed</span><span>{metrics["allowed_requests"]} ({allow_rate}%)</span></div>
                <div class="bar-track"><div class="bar-fill green" style="width:{allow_rate}%"></div></div>
            </div>
            <div class="section-head" style="margin-top:28px">Top Triggered Rules</div>
            <table>
                <thead><tr><th>Rule ID</th><th style="text-align:right">Hits</th></tr></thead>
                <tbody>{rules_rows}</tbody>
            </table>
            <div class="section-head" style="margin-top:28px">Configuration</div>
            <div class="config-row"><span class="config-key">WAF Mode</span><span class="config-val">{Config.WAF_MODE}</span></div>
            <div class="config-row"><span class="config-key">Threshold</span><span class="config-val">{Config.ANOMALY_THRESHOLD}</span></div>
            <div class="config-row"><span class="config-key">Upstream</span><span class="config-val">{Config.UPSTREAM_URL}</span></div>
            <div class="config-row"><span class="config-key">Log File</span><span class="config-val">{Config.LOG_FILE}</span></div>
            <div class="config-row"><span class="config-key">Rate Limit</span><span class="config-val">{RATE_LIMIT_MAX}/{RATE_LIMIT_WINDOW}s</span></div>
        </div>
        <div class="main-panel">
            <div class="section-head">Recent Blocked Requests</div>
            <table>
                <thead>
                    <tr>
                        <th>Timestamp</th>
                        <th>Source IP</th>
                        <th>Request</th>
                        <th>Rules</th>
                        <th style="text-align:right">Score</th>
                    </tr>
                </thead>
                <tbody>{log_rows}</tbody>
            </table>
        </div>
    </div>
    <div class="footer">Bastion WAF v1.0</div>
</body>
</html>"""
    return HTMLResponse(content=html, status_code=200)




@app.get("/waf/config", tags=["Config"])
async def get_config() -> JSONResponse:
    """Get current configuration."""
    return JSONResponse({
        "mode": Config.WAF_MODE,
        "anomaly_threshold": Config.ANOMALY_THRESHOLD,
        "upstream_url": Config.UPSTREAM_URL,
        "log_file": Config.LOG_FILE,
        "rules_file": Config.RULES_FILE,
    })


@app.api_route("/{path_name:path}", methods=["GET", "POST", "PUT", "DELETE", "PATCH", "HEAD", "OPTIONS"])
async def proxy_request(request: Request, path_name: str) -> Response:
    """
    Main proxy handler - intercepts all requests.
    """
    try:
        client_ip = request.client.host if request.client else "unknown"

        # ── Rate limit check (P3 improvement) ───────────────────────────────
        if _is_rate_limited(client_ip):
            metrics["rate_limited_requests"] += 1
            metrics["blocked_requests"] += 1
            return JSONResponse(
                {"error": "Too Many Requests", "retry_after": RATE_LIMIT_WINDOW},
                status_code=429,
                headers={"Retry-After": str(RATE_LIMIT_WINDOW)},
            )

        # Update metrics
        metrics["total_requests"] += 1

        # ── Binary asset fast-path ───────────────────────────────────────────
        # Still inspect headers/cookies even for binary assets (WEAKNESS 2 fix)
        if inspector.should_bypass(request.url.path, request.method):
            headers = dict(request.headers)
            hdr_score, hdr_rules = inspector.inspect_headers_only(headers)

            if hdr_score >= Config.ANOMALY_THRESHOLD:
                # Malicious header on a static asset path — block it
                metrics["blocked_requests"] += 1
                incident_id = waf_logger.log_blocked_request(
                    client_ip=client_ip,
                    method=request.method,
                    path=request.url.path,
                    triggered_rules=hdr_rules,
                    total_score=hdr_score,
                    user_agent=headers.get("user-agent", "Unknown"),
                    headers=headers,
                    raw_query_string=str(request.url.query or ""),
                    raw_body="",
                )
                block_page = get_block_page_html(
                    incident_id=incident_id,
                    reason="Malicious header detected on static asset request",
                    triggered_rules=hdr_rules,
                    anomaly_score=hdr_score,
                    client_ip=client_ip,
                )
                return HTMLResponse(content=block_page, status_code=403,
                                    headers={"X-WAF-Incident-ID": incident_id})

            logger.debug(f"Bypassing body inspection (binary asset): {request.method} {request.url.path}")
            metrics["allowed_requests"] += 1
            status_code, response_headers, response_body = await proxy.forward_request(
                method=request.method,
                path=request.url.path,
                query_string=str(request.url.query or ""),
                headers=headers,
                body=await request.body(),
            )
            return Response(
                content=response_body,
                status_code=status_code,
                headers=response_headers,
            )
        
        # ── Full inspection path ─────────────────────────────────────────────
        headers = dict(request.headers)
        body = await request.body()
        body_str = body.decode("utf-8", errors="replace")
        query_string = str(request.url.query or "")
        
        # Inspect the request
        is_allowed, anomaly_score, triggered_rules = inspector.inspect(
            method=request.method,
            path=request.url.path,
            headers=headers,
            body=body_str,
            query_string=query_string,
        )
        
        # Handle blocked requests
        if not is_allowed:
            metrics["blocked_requests"] += 1
            
            # Log the blocked request (with raw payload per project spec)
            incident_id = waf_logger.log_blocked_request(
                client_ip=request.client.host if request.client else "unknown",
                method=request.method,
                path=request.url.path,
                triggered_rules=triggered_rules,
                total_score=anomaly_score,
                user_agent=headers.get("user-agent", "Unknown"),
                headers=headers,
                raw_query_string=query_string,
                raw_body=body_str[:500],
            )
            
            # Update rule metrics
            for rule in triggered_rules:
                rule_id = rule.get("id", "unknown")
                if rule_id not in metrics["triggered_rules"]:
                    metrics["triggered_rules"][rule_id] = 0
                metrics["triggered_rules"][rule_id] += 1
            
            # Return block page
            block_page = get_block_page_html(
                incident_id=incident_id,
                reason="Malicious payload detected in request",
                triggered_rules=triggered_rules,
                anomaly_score=anomaly_score,
                client_ip=request.client.host if request.client else "",
            )
            
            logger.warning(
                f"BLOCKED: {request.method} {request.url.path} "
                f"from {request.client.host} "
                f"(Score: {anomaly_score}, Incident: {incident_id})"
            )
            
            return HTMLResponse(
                content=block_page,
                status_code=403,
                headers={"X-WAF-Incident-ID": incident_id},
            )
        
        # Handle allowed requests
        metrics["allowed_requests"] += 1
        
        waf_logger.log_allowed_request(
            client_ip=request.client.host if request.client else "unknown",
            method=request.method,
            path=request.url.path,
        )
        
        logger.debug(f"ALLOWED: {request.method} {request.url.path} (Score: {anomaly_score})")
        
        # Forward to upstream
        status_code, response_headers, response_body = await proxy.forward_request(
            method=request.method,
            path=request.url.path,
            query_string=query_string,
            headers=headers,
            body=body,
        )
        
        # Add WAF headers to response
        response_headers["X-WAF-Protected"] = "true"
        response_headers["X-WAF-Mode"] = Config.WAF_MODE
        
        return Response(
            content=response_body,
            status_code=status_code,
            headers=response_headers,
        )
    
    except Exception as e:
        logger.error(f"Error processing request: {e}", exc_info=True)
        metrics["blocked_requests"] += 1
        return JSONResponse(
            {"error": "Internal Server Error"},
            status_code=500,
        )


if __name__ == "__main__":
    uvicorn.run(
        app,
        host=Config.WAF_HOST,
        port=Config.WAF_PORT,
        log_level="info",
    )
