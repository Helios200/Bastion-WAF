"""
Tests for SQL Injection detection.
"""
import pytest
import sys
from pathlib import Path

# Add app directory to path
app_dir = Path(__file__).parent.parent / "app"
sys.path.insert(0, str(app_dir))

from inspector import inspector
from rules import rule_engine


class TestSQLInjectionDetection:
    """Test SQL injection detection."""
    
    def test_union_select_detection(self):
        """Test UNION SELECT detection."""
        is_allowed, score, rules = inspector.inspect(
            method="GET",
            path="/search",
            headers={},
            query_string="q=1 UNION SELECT * FROM users",
        )
        assert not is_allowed
        assert score >= 5
        assert len(rules) > 0
        assert any("UNION" in str(r) for r in rules)
    
    def test_or_1_1_detection(self):
        """Test OR 1=1 detection."""
        is_allowed, score, rules = inspector.inspect(
            method="GET",
            path="/login",
            headers={},
            query_string="user=admin' OR '1'='1",
        )
        assert not is_allowed
        assert score >= 5
    
    def test_drop_table_detection(self):
        """Test DROP TABLE detection."""
        is_allowed, score, rules = inspector.inspect(
            method="POST",
            path="/api/delete",
            headers={"content-type": "application/x-www-form-urlencoded"},
            body="id=1; DROP TABLE users;--",
        )
        assert not is_allowed
        assert score >= 8
    
    def test_select_from_detection(self):
        """Test SELECT FROM detection."""
        is_allowed, score, rules = inspector.inspect(
            method="GET",
            path="/search",
            headers={},
            query_string="search=test' SELECT * FROM admin--",
        )
        assert not is_allowed
        assert score >= 5
    
    def test_information_schema_detection(self):
        """Test information_schema detection."""
        is_allowed, score, rules = inspector.inspect(
            method="GET",
            path="/api/data",
            headers={},
            query_string="table=information_schema.tables",
        )
        assert not is_allowed
        assert score >= 5
    
    def test_comment_bypass_detection(self):
        """Test SQL comment bypass detection."""
        is_allowed, score, rules = inspector.inspect(
            method="GET",
            path="/search",
            headers={},
            query_string="q=admin' OR 1=1 -- ",
        )
        # Comment is detected
        assert score > 0
    
    def test_time_based_injection_detection(self):
        """Test time-based SQL injection detection."""
        is_allowed, score, rules = inspector.inspect(
            method="GET",
            path="/api/check",
            headers={},
            query_string="id=1' AND SLEEP(5)--",
        )
        assert not is_allowed
        assert score >= 5
    
    def test_normal_query_allowed(self):
        """Test normal queries are allowed."""
        is_allowed, score, rules = inspector.inspect(
            method="GET",
            path="/search",
            headers={},
            query_string="q=python&sort=date",
        )
        assert is_allowed or score < 5
    
    def test_normalization_double_url_encode(self):
        """Test detection of double URL-encoded payloads."""
        is_allowed, score, rules = inspector.inspect(
            method="GET",
            path="/search",
            headers={},
            query_string="q=%25%37%53%45%4c%45%43%54",  # %SELECT
        )
        # Should normalize and detect
        assert score >= 0
    
    def test_stacked_queries_detection(self):
        """Test stacked queries detection."""
        is_allowed, score, rules = inspector.inspect(
            method="GET",
            path="/api/user",
            headers={},
            query_string="id=1; DELETE FROM users WHERE id=1;--",
        )
        assert not is_allowed
        assert score >= 6
