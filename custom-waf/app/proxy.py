"""
HTTP proxy implementation for the Custom WAF.
"""
import logging
import httpx
from typing import Dict, Tuple, Any

from config import Config

logger = logging.getLogger(__name__)


class ReverseProxy:
    """HTTP reverse proxy."""
    
    def __init__(self, upstream_url: str = None):
        """Initialize reverse proxy."""
        self.upstream_url = upstream_url or Config.UPSTREAM_URL
        self.timeout = Config.REQUEST_TIMEOUT
        self.client = httpx.AsyncClient(
            timeout=self.timeout,
            follow_redirects=False,  # WAF must NOT follow redirects (SSRF risk)
        )
    
    async def forward_request(
        self,
        method: str,
        path: str,
        query_string: str,
        headers: Dict[str, str],
        body: bytes = None,
    ) -> Tuple[int, Dict[str, str], bytes]:
        """
        Forward request to upstream application.
        
        Returns:
            Tuple of (status_code, response_headers, response_body)
        """
        # Build upstream URL
        upstream_path = path
        if query_string:
            upstream_path = f"{path}?{query_string}"
        
        url = f"{self.upstream_url}{upstream_path}"
        
        # Filter headers - remove host and other proxy headers
        filtered_headers = {}
        skip_headers = {
            "host",
            "connection",
            "content-length",  # Will be recalculated
            "transfer-encoding",
        }
        
        for key, value in headers.items():
            if key.lower() not in skip_headers:
                filtered_headers[key] = value

        # Set Host to the upstream hostname so DVWA PHP sessions work
        from urllib.parse import urlparse as _urlparse
        upstream_host = _urlparse(self.upstream_url).netloc or "dvwa"
        filtered_headers["Host"] = upstream_host
        filtered_headers["X-Forwarded-For"] = headers.get("x-forwarded-for", "127.0.0.1")
        filtered_headers["X-Forwarded-Proto"] = "http"
        filtered_headers["X-Forwarded-Host"] = headers.get("host", "localhost")
        
        try:
            logger.debug(f"Forwarding: {method} {url}")
            
            response = await self.client.request(
                method=method,
                url=url,
                headers=filtered_headers,
                content=body,
            )
            
            # Extract response data
            status_code = response.status_code
            
            # Filter out headers that conflict with httpx automatic decompression and FastAPI
            response_headers = {}
            for k, v in response.headers.items():
                if k.lower() not in {"content-length", "content-encoding", "transfer-encoding"}:
                    response_headers[k] = v
                    
            response_body = response.content
            
            logger.debug(f"Response: {status_code} from {url}")
            
            return status_code, response_headers, response_body
        
        except httpx.TimeoutException:
            logger.error(f"Timeout forwarding to {url}")
            return 504, {"content-type": "text/plain"}, b"Gateway Timeout"
        
        except httpx.ConnectError as e:
            logger.error(f"Connection error to {url}: {e}")
            return 502, {"content-type": "text/plain"}, b"Bad Gateway"
        
        except Exception as e:
            logger.error(f"Error forwarding request: {e}")
            return 500, {"content-type": "text/plain"}, b"Internal Server Error"
    
    async def close(self) -> None:
        """Close the client."""
        await self.client.aclose()


# Global proxy instance
proxy = ReverseProxy()
