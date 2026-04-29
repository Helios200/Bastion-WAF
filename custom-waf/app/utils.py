"""
Utility functions for the Custom WAF.
"""
import uuid
from datetime import datetime
from typing import Any, Dict
import logging

logger = logging.getLogger(__name__)


def generate_incident_id() -> str:
    """Generate a unique incident ID."""
    return str(uuid.uuid4())


def get_current_timestamp() -> str:
    """Get current timestamp in ISO-8601 format."""
    return datetime.utcnow().isoformat() + "Z"


def normalize_string(value: str) -> str:
    """
    Normalize a string for inspection.
    Handles multiple encoding layers and whitespace.

    Order matters:
      1. URL-decode (double pass catches double-encoded payloads)
      2. HTML-entity unescape  (must happen BEFORE lowercase so &#60; → <)
      3. Lowercase
      4. Whitespace collapse
      5. Null-byte strip

    NOTE: We do NOT strip SQL comments (-- / # / /* */) here.
    Rule SQLI-009 is responsible for detecting them — stripping
    them during normalization would make that rule unreachable.
    """
    if not isinstance(value, str):
        return str(value)

    result = value

    # 1a. URL-decode (first pass)
    try:
        from urllib.parse import unquote
        result = unquote(result)
    except Exception as e:
        logger.debug(f"URL decode error: {e}")

    # 1b. URL-decode (second pass – catches double-encoded payloads like %2527)
    try:
        from urllib.parse import unquote
        result = unquote(result)
    except Exception as e:
        logger.debug(f"Double URL decode error: {e}")

    # 2. HTML entity decode  (&#60; → <  |  &lt; → <  |  &#x3c; → <)
    try:
        import html
        result = html.unescape(result)
    except Exception as e:
        logger.debug(f"HTML unescape error: {e}")

    # 3. Lowercase for case-insensitive matching
    result = result.lower()

    # 4. Collapse whitespace (tabs, newlines, multiple spaces → single space)
    import re
    result = re.sub(r'[\s\t\r\n]+', ' ', result)

    # 5. Strip null bytes (used in path-truncation attacks)
    result = result.replace('\x00', '')

    return result


def extract_domain(url: str) -> str:
    """Extract domain from URL."""
    try:
        from urllib.parse import urlparse
        parsed = urlparse(url)
        return parsed.netloc or url
    except Exception:
        return url


def safe_json(obj: Any) -> Dict:
    """Convert object to JSON-safe dictionary."""
    if isinstance(obj, dict):
        return {k: safe_json(v) for k, v in obj.items()}
    elif isinstance(obj, (list, tuple)):
        return [safe_json(i) for i in obj]
    elif isinstance(obj, bytes):
        try:
            return obj.decode('utf-8', errors='replace')
        except Exception:
            return str(obj)
    elif hasattr(obj, '__dict__'):
        return safe_json(obj.__dict__)
    else:
        return obj
