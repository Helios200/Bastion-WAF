"""
HTML block page for denied requests.
"""


def get_block_page_html(incident_id: str, reason: str = "Request blocked by security policy") -> str:
    """Generate HTML block page."""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Request Blocked</title>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            display: flex;
            align-items: center;
            justify-content: center;
            padding: 20px;
        }}
        
        .container {{
            background: white;
            border-radius: 10px;
            box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
            max-width: 600px;
            width: 100%;
            padding: 40px;
            text-align: center;
        }}
        
        .icon {{
            font-size: 64px;
            margin-bottom: 20px;
        }}
        
        h1 {{
            color: #333;
            margin-bottom: 10px;
            font-size: 28px;
        }}
        
        .subtitle {{
            color: #666;
            margin-bottom: 20px;
            font-size: 16px;
        }}
        
        .reason {{
            background: #f5f5f5;
            border-left: 4px solid #667eea;
            padding: 15px;
            margin: 20px 0;
            text-align: left;
            border-radius: 4px;
            color: #555;
            font-size: 14px;
        }}
        
        .incident-id {{
            background: #f9f9f9;
            padding: 15px;
            border-radius: 4px;
            margin: 20px 0;
            font-family: 'Courier New', monospace;
            font-size: 12px;
            color: #666;
            word-break: break-all;
        }}
        
        .incident-label {{
            font-weight: bold;
            color: #333;
            display: block;
            margin-bottom: 5px;
        }}
        
        .footer {{
            color: #999;
            font-size: 12px;
            margin-top: 20px;
            padding-top: 20px;
            border-top: 1px solid #eee;
        }}
        
        .warning {{
            color: #d9534f;
            font-weight: bold;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="icon">🛡️</div>
        <h1>Request Blocked</h1>
        <p class="subtitle">Your request was blocked by the security gateway</p>
        
        <div class="reason">
            <strong>Reason:</strong><br>
            {reason}
        </div>
        
        <div class="incident-id">
            <span class="incident-label">Incident ID:</span>
            {incident_id}
        </div>
        
        <p class="footer">
            If you believe this is a mistake, please contact your system administrator<br>
            and provide the <span class="warning">Incident ID</span> above.
        </p>
    </div>
</body>
</html>"""
