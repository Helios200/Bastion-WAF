"""
Request inspection engine for the Custom WAF.
"""
import logging
from typing import Dict, Any, Tuple
from urllib.parse import parse_qs, urlparse

from rules import rule_engine
from config import Config
from utils import normalize_string

logger = logging.getLogger(__name__)


class RequestInspector:
    """Inspects incoming requests for malicious content."""
    
    def __init__(self):
        """Initialize inspector."""
        self.rule_engine = rule_engine
        self.anomaly_threshold = Config.ANOMALY_THRESHOLD
        self.waf_mode = Config.WAF_MODE
    
    def inspect(
        self,
        method: str,
        path: str,
        headers: Dict[str, str],
        body: str = "",
        query_string: str = "",
    ) -> Tuple[bool, int, list]:
        """
        Inspect a request.
        
        Args:
            method: HTTP method
            path: Request path
            headers: Request headers dictionary
            body: Request body
            query_string: Query string
        
        Returns:
            Tuple of (is_allowed, anomaly_score, triggered_rules)
        """
        # Extract components
        uri = f"{method.upper()} {path}"
        cookies = headers.get("cookie", "")
        
        # Evaluate rules
        score, triggered_rules = self.rule_engine.evaluate(
            uri=uri,
            query_string=query_string,
            headers=headers,
            cookies=cookies,
            body=body,
        )
        
        # Determine if request is blocked
        is_allowed = True
        
        if self.waf_mode == "blocking":
            if score >= self.anomaly_threshold:
                is_allowed = False
                logger.warning(
                    f"Request blocked: {method} {path} (Score: {score}/{self.anomaly_threshold})"
                )
        elif self.waf_mode == "detection-only":
            # In detection-only mode, log but don't block
            if score >= self.anomaly_threshold:
                logger.warning(
                    f"Detection-only: {method} {path} would be blocked (Score: {score}/{self.anomaly_threshold})"
                )
        
        return is_allowed, score, triggered_rules
    
    def should_bypass(self, path: str, method: str) -> bool:
        """
        Check if this request should bypass inspection.
        
        Some paths don't need inspection.
        """
        # Static assets typically don't need inspection
        static_extensions = [
            ".css", ".js", ".png", ".jpg", ".jpeg", ".gif",
            ".ico", ".svg", ".woff", ".woff2", ".ttf", ".eot"
        ]
        
        for ext in static_extensions:
            if path.lower().endswith(ext):
                return True
        
        return False


# Global inspector instance
inspector = RequestInspector()
