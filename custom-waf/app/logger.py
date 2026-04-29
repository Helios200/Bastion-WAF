"""
Logging system for blocked requests.
"""
import json
import logging
from pathlib import Path
from typing import List, Dict, Any
from datetime import datetime

from config import Config
from utils import generate_incident_id, get_current_timestamp


class WAFLogger:
    """Logger for WAF events."""
    
    def __init__(self, log_file: str = None):
        """Initialize WAF logger."""
        self.log_file = log_file or Config.LOG_FILE
        self._ensure_log_file()
        self.logger = logging.getLogger("waf")
    
    def _ensure_log_file(self) -> None:
        """Ensure log file and directory exist."""
        log_path = Path(self.log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        if not log_path.exists():
            log_path.touch()
    
    def log_blocked_request(
        self,
        client_ip: str,
        method: str,
        path: str,
        triggered_rules: List[Dict[str, Any]],
        total_score: int,
        user_agent: str = None,
        headers: Dict = None,
        raw_query_string: str = "",
        raw_body: str = "",
    ) -> str:
        """
        Log a blocked request in JSONL format.
        Includes the raw malicious payload as required by the project spec.

        Returns the incident ID.
        """
        incident_id = generate_incident_id()
        
        log_entry = {
            "incident_id": incident_id,
            "timestamp": get_current_timestamp(),
            "attacker_ip": client_ip,
            "method": method,
            "path": path,
            # Raw malicious payload (required by project spec)
            "malicious_payload": {
                "query_string": raw_query_string[:1000] if raw_query_string else "",
                "body_snippet": raw_body[:500] if raw_body else "",
            },
            "triggered_rules": triggered_rules,
            "total_score": total_score,
            "action": "blocked",
            "user_agent": user_agent or "Unknown",
            "headers_count": len(headers) if headers else 0,
        }
        
        try:
            with open(self.log_file, "a") as f:
                f.write(json.dumps(log_entry) + "\n")
            
            self.logger.warning(
                f"Request blocked: {client_ip} {method} {path} "
                f"(Score: {total_score}, Rules: {len(triggered_rules)})"
            )
        except Exception as e:
            self.logger.error(f"Failed to write log entry: {e}")
        
        return incident_id
    
    def log_allowed_request(
        self,
        client_ip: str,
        method: str,
        path: str,
    ) -> None:
        """Log an allowed request (debug level)."""
        self.logger.debug(f"Request allowed: {client_ip} {method} {path}")
    
    def get_blocked_requests_count(self) -> int:
        """Get count of blocked requests."""
        try:
            with open(self.log_file, "r") as f:
                return len([line for line in f if line.strip()])
        except Exception:
            return 0
    
    def read_logs(self, limit: int = 100) -> List[Dict]:
        """Read recent log entries."""
        logs = []
        try:
            with open(self.log_file, "r") as f:
                lines = f.readlines()
                for line in lines[-limit:]:
                    if line.strip():
                        try:
                            logs.append(json.loads(line))
                        except json.JSONDecodeError:
                            pass
        except Exception as e:
            self.logger.error(f"Failed to read logs: {e}")
        
        return logs


# Global logger instance
waf_logger = WAFLogger()
