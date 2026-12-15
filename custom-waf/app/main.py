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
from dashboard import render_dashboard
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
async def dashboard(snapshot: bool = False) -> Response:
    """Render the console, or send a data-only refresh to the existing view."""
    return render_dashboard(metrics, inspector.rule_engine.rules, Config, snapshot)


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
