"""
Request inspection engine for the Custom WAF.
"""
import logging
from typing import Dict, Tuple

from rules import rule_engine
from config import Config
from utils import normalize_string

logger = logging.getLogger(__name__)

# Extensions that are true binary assets — no text payload possible in the body.
# CSS/JS are intentionally excluded because query params + cookies on those paths
# can still carry attack payloads.
_BINARY_EXTENSIONS = {
    ".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp", ".ico",
    ".woff", ".woff2", ".ttf", ".eot", ".otf",
    ".pdf", ".zip", ".tar", ".gz", ".rar",
    ".mp4", ".mp3", ".avi", ".mov",
}


class RequestInspector:
    """Inspects incoming HTTP requests for malicious content."""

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
        Inspect a request against all WAF rules.

        Args:
            method:       HTTP method (GET, POST, …)
            path:         Request path  (/vulnerabilities/sqli/)
            headers:      Request headers dictionary
            body:         Decoded request body string
            query_string: Raw query string (everything after ?)

        Returns:
            Tuple of (is_allowed, anomaly_score, triggered_rules)
        """
        uri = f"{method.upper()} {path}"
        cookies = headers.get("cookie", "")

        score, triggered_rules = self.rule_engine.evaluate(
            uri=uri,
            query_string=query_string,
            headers=headers,
            cookies=cookies,
            body=body,
        )

        is_allowed = True

        if self.waf_mode == "blocking":
            if score >= self.anomaly_threshold:
                is_allowed = False
                logger.warning(
                    f"Request blocked: {method} {path} "
                    f"(Score: {score}/{self.anomaly_threshold})"
                )
        elif self.waf_mode == "detection-only":
            if score >= self.anomaly_threshold:
                logger.warning(
                    f"Detection-only: {method} {path} would be blocked "
                    f"(Score: {score}/{self.anomaly_threshold})"
                )

        return is_allowed, score, triggered_rules

    def should_bypass(self, path: str, method: str) -> bool:
        """
        Return True ONLY for true binary assets that cannot carry text payloads.

        Design decision:
        - CSS / JS are NOT bypassed — query params or cookies on those paths
          can still carry SQLi / XSS payloads.
        - Only image/font/archive/media files are bypassed (pure binary content).
        - Even for bypassed paths the caller should still inspect headers/cookies
          if it wants full coverage (main.py handles this).

        Previously this function also skipped .css and .js which is wrong:
        GET /styles.css?q=<script>alert(1)</script>  ← would have been missed.
        """
        # Extract just the path component (strip query string if accidentally included)
        clean_path = path.split("?")[0].lower()

        for ext in _BINARY_EXTENSIONS:
            if clean_path.endswith(ext):
                logger.debug(f"Bypassing binary asset: {path}")
                return True

        return False

    def inspect_headers_only(
        self, headers: Dict[str, str]
    ) -> Tuple[int, list]:
        """
        Inspect only headers and cookies.
        Used for binary asset requests that skip full inspection.

        Returns:
            Tuple of (anomaly_score, triggered_rules)
        """
        cookies = headers.get("cookie", "")
        score, triggered_rules = self.rule_engine.evaluate(
            uri="",
            query_string="",
            headers=headers,
            cookies=cookies,
            body="",
        )
        return score, triggered_rules


# Global inspector instance
inspector = RequestInspector()
