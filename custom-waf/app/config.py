"""
Configuration management for the Custom WAF.
"""
import os
from typing import Optional


class Config:
    """WAF Configuration."""

    # Server settings
    WAF_HOST: str = os.getenv("WAF_HOST", "0.0.0.0")
    WAF_PORT: int = int(os.getenv("WAF_PORT", "8000"))
    
    # WAF Mode: "blocking" or "detection-only"
    WAF_MODE: str = os.getenv("WAF_MODE", "blocking")
    
    # Anomaly threshold for blocking
    ANOMALY_THRESHOLD: int = int(os.getenv("ANOMALY_THRESHOLD", "5"))
    
    # Upstream application
    UPSTREAM_URL: str = os.getenv("UPSTREAM_URL", "http://localhost:3000")
    
    # Logging
    LOG_FILE: str = os.getenv("LOG_FILE", "/app/logs/blocked_requests.jsonl")
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    
    # Rules file
    RULES_FILE: str = os.getenv("RULES_FILE", "/app/rules/rules.yaml")
    
    # Timeouts
    REQUEST_TIMEOUT: int = int(os.getenv("REQUEST_TIMEOUT", "30"))
    
    @staticmethod
    def validate() -> bool:
        """Validate configuration."""
        if Config.WAF_MODE not in ["blocking", "detection-only"]:
            raise ValueError(f"Invalid WAF_MODE: {Config.WAF_MODE}")
        
        if Config.ANOMALY_THRESHOLD < 0:
            raise ValueError("ANOMALY_THRESHOLD must be >= 0")
        
        if not Config.UPSTREAM_URL:
            raise ValueError("UPSTREAM_URL is required")
        
        return True


# Ensure configuration is valid on import
Config.validate()
