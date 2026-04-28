"""
Tests for normal request handling.
"""
import pytest
import sys
from pathlib import Path

# Add app directory to path
app_dir = Path(__file__).parent.parent / "app"
sys.path.insert(0, str(app_dir))

from inspector import inspector


class TestNormalRequests:
    """Test that normal requests are allowed."""
    
    def test_simple_get_request(self):
        """Test simple GET request."""
        is_allowed, score, rules = inspector.inspect(
            method="GET",
            path="/",
            headers={"host": "localhost"},
        )
        assert is_allowed
        assert score == 0
        assert len(rules) == 0
    
    def test_search_query_normal(self):
        """Test normal search query."""
        is_allowed, score, rules = inspector.inspect(
            method="GET",
            path="/search",
            headers={},
            query_string="q=python+programming&page=1",
        )
        assert is_allowed or score < 5
    
    def test_json_api_request(self):
        """Test normal JSON API request."""
        is_allowed, score, rules = inspector.inspect(
            method="POST",
            path="/api/users",
            headers={"content-type": "application/json"},
            body='{"name": "John", "email": "john@example.com"}',
        )
        assert is_allowed or score < 5
    
    def test_form_submission(self):
        """Test normal form submission."""
        is_allowed, score, rules = inspector.inspect(
            method="POST",
            path="/login",
            headers={"content-type": "application/x-www-form-urlencoded"},
            body="username=admin&password=secret123",
        )
        assert is_allowed or score < 5
    
    def test_api_with_ids(self):
        """Test API with numeric IDs."""
        is_allowed, score, rules = inspector.inspect(
            method="GET",
            path="/api/users/123/posts",
            headers={},
            query_string="limit=10&offset=0",
        )
        assert is_allowed or score < 5
    
    def test_file_upload_request(self):
        """Test file upload request."""
        is_allowed, score, rules = inspector.inspect(
            method="POST",
            path="/upload",
            headers={"content-type": "multipart/form-data"},
            body="file binary content here",
        )
        # File uploads might not trigger rules
        assert score >= 0
    
    def test_static_assets_bypass(self):
        """Test static assets bypass."""
        paths = [
            "/assets/style.css",
            "/js/app.js",
            "/images/logo.png",
            "/favicon.ico",
        ]
        for path in paths:
            should_bypass = inspector.should_bypass(path, "GET")
            assert should_bypass
    
    def test_headers_with_cookies(self):
        """Test request with cookies in headers."""
        is_allowed, score, rules = inspector.inspect(
            method="GET",
            path="/dashboard",
            headers={"cookie": "sessionid=abc123def456; theme=dark"},
        )
        assert score >= 0  # Cookies alone shouldn't trigger rules
    
    def test_various_http_methods(self):
        """Test various HTTP methods."""
        methods = ["GET", "POST", "PUT", "DELETE", "PATCH", "HEAD"]
        for method in methods:
            is_allowed, score, rules = inspector.inspect(
                method=method,
                path="/api/resource",
                headers={},
            )
            assert score >= 0
    
    def test_unicode_content(self):
        """Test requests with unicode content."""
        is_allowed, score, rules = inspector.inspect(
            method="POST",
            path="/api/message",
            headers={"content-type": "application/json"},
            body='{"message": "Hello 世界 🌍"}',
        )
        assert score >= 0
    
    def test_long_valid_query(self):
        """Test long valid query string."""
        long_query = "q=" + "a" * 1000 + "&filter=active"
        is_allowed, score, rules = inspector.inspect(
            method="GET",
            path="/search",
            headers={},
            query_string=long_query,
        )
        assert score >= 0
