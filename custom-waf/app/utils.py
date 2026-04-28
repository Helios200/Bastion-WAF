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
    """
    if not isinstance(value, str):
        return str(value)
    
    result = value
    
    # URL decode (first pass)
    try:
        from urllib.parse import unquote
        result = unquote(result)
    except Exception as e:
        logger.debug(f"URL decode error: {e}")
    
    # URL decode (second pass - double encoding)
    try:
        from urllib.parse import unquote
        result = unquote(result)
    except Exception as e:
        logger.debug(f"Double URL decode error: {e}")
    
    # HTML entity decode
    try:
        import html
        result = html.unescape(result)
    except Exception as e:
        logger.debug(f"HTML unescape error: {e}")
    
    # Convert to lowercase for pattern matching
    result = result.lower()
    
    # Normalize whitespace (replace multiple spaces/tabs/newlines with single space)
    import re
    result = re.sub(r'\s+', ' ', result)
    
    # Remove null bytes
    result = result.replace('\x00', '')
    
    # Remove common SQL comments temporarily to normalize
    result = re.sub(r'--\s*', ' ', result)
    result = re.sub(r'#\s*', ' ', result)
    result = re.sub(r'/\*.*?\*/', ' ', result, flags=re.DOTALL)
    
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
