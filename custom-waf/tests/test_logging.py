"""
Tests for logging functionality.
"""
import pytest
import sys
import json
import tempfile
from pathlib import Path

# Add app directory to path
app_dir = Path(__file__).parent.parent / "app"
sys.path.insert(0, str(app_dir))

from logger import WAFLogger


class TestLogging:
    """Test WAF logging system."""
    
    def test_log_file_creation(self):
        """Test log file is created."""
        with tempfile.TemporaryDirectory() as tmpdir:
            log_file = Path(tmpdir) / "test.jsonl"
            logger = WAFLogger(str(log_file))
            
            assert log_file.exists()
    
    def test_blocked_request_logging(self):
        """Test blocked request logging."""
        with tempfile.TemporaryDirectory() as tmpdir:
            log_file = Path(tmpdir) / "blocked.jsonl"
            logger = WAFLogger(str(log_file))
            
            incident_id = logger.log_blocked_request(
                client_ip="192.168.1.100",
                method="GET",
                path="/search",
                triggered_rules=[
                    {
                        "id": "SQLI-001",
                        "name": "SQL Injection",
                        "category": "SQL Injection",
                        "severity": "High",
                        "score": 5,
                        "matched_payload": "' OR '1'='1",
                    }
                ],
                total_score=5,
                user_agent="Mozilla/5.0",
            )
            
            assert incident_id
            assert log_file.exists()
            
            # Read log file
            with open(log_file, "r") as f:
                log_entry = json.loads(f.readline())
            
            assert log_entry["incident_id"] == incident_id
            assert log_entry["attacker_ip"] == "192.168.1.100"
            assert log_entry["method"] == "GET"
            assert log_entry["action"] == "blocked"
            assert len(log_entry["triggered_rules"]) == 1
    
    def test_multiple_log_entries(self):
        """Test logging multiple entries."""
        with tempfile.TemporaryDirectory() as tmpdir:
            log_file = Path(tmpdir) / "multi.jsonl"
            logger = WAFLogger(str(log_file))
            
            # Log multiple incidents
            for i in range(5):
                logger.log_blocked_request(
                    client_ip=f"192.168.1.{100+i}",
                    method="GET",
                    path=f"/api/endpoint{i}",
                    triggered_rules=[],
                    total_score=5,
                )
            
            # Read all entries
            entries = logger.read_logs()
            assert len(entries) >= 5
    
    def test_log_entry_format(self):
        """Test log entry has correct format."""
        with tempfile.TemporaryDirectory() as tmpdir:
            log_file = Path(tmpdir) / "format.jsonl"
            logger = WAFLogger(str(log_file))
            
            logger.log_blocked_request(
                client_ip="10.0.0.1",
                method="POST",
                path="/api/data",
                triggered_rules=[
                    {
                        "id": "XSS-001",
                        "name": "XSS Detection",
                        "category": "XSS",
                        "severity": "High",
                        "score": 5,
                        "matched_payload": "<script>",
                    }
                ],
                total_score=5,
                user_agent="TestAgent/1.0",
                headers={"content-type": "application/json"},
            )
            
            with open(log_file, "r") as f:
                entry = json.loads(f.readline())
            
            # Verify required fields
            assert "incident_id" in entry
            assert "timestamp" in entry
            assert "attacker_ip" in entry
            assert "method" in entry
            assert "path" in entry
            assert "triggered_rules" in entry
            assert "total_score" in entry
            assert "action" in entry
            assert "user_agent" in entry
    
    def test_get_blocked_requests_count(self):
        """Test getting blocked requests count."""
        with tempfile.TemporaryDirectory() as tmpdir:
            log_file = Path(tmpdir) / "count.jsonl"
            logger = WAFLogger(str(log_file))
            
            initial_count = logger.get_blocked_requests_count()
            assert initial_count == 0
            
            # Add entries
            for i in range(3):
                logger.log_blocked_request(
                    client_ip="127.0.0.1",
                    method="GET",
                    path="/",
                    triggered_rules=[],
                    total_score=5,
                )
            
            final_count = logger.get_blocked_requests_count()
            assert final_count == 3
    
    def test_read_logs_limit(self):
        """Test reading logs with limit."""
        with tempfile.TemporaryDirectory() as tmpdir:
            log_file = Path(tmpdir) / "limit.jsonl"
            logger = WAFLogger(str(log_file))
            
            # Add 10 entries
            for i in range(10):
                logger.log_blocked_request(
                    client_ip="127.0.0.1",
                    method="GET",
                    path=f"/path{i}",
                    triggered_rules=[],
                    total_score=5,
                )
            
            # Read with limit
            logs = logger.read_logs(limit=5)
            assert len(logs) == 5
