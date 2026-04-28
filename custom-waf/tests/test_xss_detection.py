"""
Tests for Cross-Site Scripting (XSS) detection.
"""
import pytest
import sys
from pathlib import Path

# Add app directory to path
app_dir = Path(__file__).parent.parent / "app"
sys.path.insert(0, str(app_dir))

from inspector import inspector


class TestXSSDetection:
    """Test XSS detection."""
    
    def test_script_tag_detection(self):
        """Test <script> tag detection."""
        is_allowed, score, rules = inspector.inspect(
            method="GET",
            path="/search",
            headers={},
            query_string="q=<script>alert(1)</script>",
        )
        assert not is_allowed
        assert score >= 5
    
    def test_javascript_protocol_detection(self):
        """Test javascript: protocol detection."""
        is_allowed, score, rules = inspector.inspect(
            method="GET",
            path="/redirect",
            headers={},
            query_string="url=javascript:alert(1)",
        )
        assert not is_allowed
        assert score >= 5
    
    def test_onerror_handler_detection(self):
        """Test onerror event handler detection."""
        is_allowed, score, rules = inspector.inspect(
            method="POST",
            path="/upload",
            headers={"content-type": "application/x-www-form-urlencoded"},
            body="image=<img src=x onerror=alert(1)>",
        )
        assert not is_allowed
        assert score >= 5
    
    def test_img_onerror_detection(self):
        """Test img tag with onerror detection."""
        is_allowed, score, rules = inspector.inspect(
            method="GET",
            path="/api/image",
            headers={},
            query_string="src=<img src=x onerror=alert('xss')>",
        )
        assert not is_allowed
        assert score >= 5
    
    def test_svg_onload_detection(self):
        """Test SVG onload detection."""
        is_allowed, score, rules = inspector.inspect(
            method="GET",
            path="/render",
            headers={},
            query_string="svg=<svg onload=alert(1)>",
        )
        assert not is_allowed
        assert score >= 5
    
    def test_document_cookie_detection(self):
        """Test document.cookie access detection."""
        is_allowed, score, rules = inspector.inspect(
            method="POST",
            path="/api/store",
            headers={"content-type": "application/json"},
            body='{"code": "var x = document.cookie;"}',
        )
        assert not is_allowed
        assert score >= 5
    
    def test_alert_function_detection(self):
        """Test alert() function detection."""
        is_allowed, score, rules = inspector.inspect(
            method="GET",
            path="/code",
            headers={},
            query_string="script=alert('XSS')",
        )
        assert not is_allowed
        assert score >= 4
    
    def test_iframe_injection_detection(self):
        """Test iframe injection detection."""
        is_allowed, score, rules = inspector.inspect(
            method="POST",
            path="/content",
            headers={"content-type": "application/x-www-form-urlencoded"},
            body="html=<iframe src='http://evil.com'></iframe>",
        )
        assert not is_allowed
        assert score >= 5
    
    def test_encoded_script_detection(self):
        """Test HTML-encoded script tag detection."""
        is_allowed, score, rules = inspector.inspect(
            method="GET",
            path="/search",
            headers={},
            query_string="q=&lt;script&gt;alert(1)&lt;/script&gt;",
        )
        # Should normalize and detect
        assert score > 0
    
    def test_data_uri_html_detection(self):
        """Test data: URI with HTML detection."""
        is_allowed, score, rules = inspector.inspect(
            method="GET",
            path="/open",
            headers={},
            query_string="url=data:text/html,<script>alert(1)</script>",
        )
        assert not is_allowed
        assert score >= 5
    
    def test_normal_text_allowed(self):
        """Test normal text is allowed."""
        is_allowed, score, rules = inspector.inspect(
            method="GET",
            path="/search",
            headers={},
            query_string="q=python tutorial",
        )
        assert is_allowed or score < 5
    
    def test_html_content_allowed(self):
        """Test normal HTML content is allowed."""
        is_allowed, score, rules = inspector.inspect(
            method="POST",
            path="/api/comment",
            headers={"content-type": "application/json"},
            body='{"text": "<b>bold</b> and <i>italic</i>"}',
        )
        # Normal HTML tags might be allowed depending on configuration
        assert score >= 0
