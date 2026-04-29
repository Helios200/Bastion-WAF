"""
HTML block page for denied requests.
Clean, full-width security block page.
"""
from datetime import datetime, timezone


def get_block_page_html(
    incident_id: str,
    reason: str = "Request blocked by security policy",
    triggered_rules: list = None,
    anomaly_score: int = 0,
    client_ip: str = "",
) -> str:
    """Generate HTML block page with full threat details."""
    triggered_rules = triggered_rules or []
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    # Build triggered rules HTML table rows
    rules_rows = ""
    for rule in triggered_rules:
        severity = rule.get("severity", "Medium")
        sev_cls = severity.lower()

        rules_rows += f"""
        <tr>
            <td class="mono">{rule.get("id", "N/A")}</td>
            <td>{rule.get("name", "Unknown")}</td>
            <td><span class="sev {sev_cls}">{severity.upper()}</span></td>
            <td class="mono right">+{rule.get("score", 0)}</td>
        </tr>"""

    rules_section = ""
    if rules_rows:
        rules_section = f"""
        <div class="section">
            <div class="section-head">Matched Rules</div>
            <table>
                <thead>
                    <tr>
                        <th>Rule</th>
                        <th>Description</th>
                        <th>Severity</th>
                        <th class="right">Score</th>
                    </tr>
                </thead>
                <tbody>
                    {rules_rows}
                </tbody>
            </table>
        </div>"""

    score_cls = "crit" if anomaly_score >= 8 else "high" if anomaly_score >= 5 else "med"

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>403 Forbidden</title>
    <style>
        * {{ margin:0; padding:0; box-sizing:border-box; }}

        body {{
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
            background: #1b1b1b;
            color: #d4d4d4;
            min-height: 100vh;
            display: flex;
            flex-direction: column;
        }}

        .topbar {{
            background: #c0392b;
            color: #fff;
            padding: 14px 32px;
            display: flex;
            align-items: center;
            justify-content: space-between;
            font-size: 13px;
            letter-spacing: 0.3px;
        }}
        .topbar-left {{
            font-weight: 700;
            font-size: 15px;
        }}
        .topbar-right {{
            font-size: 12px;
            opacity: 0.85;
        }}

        .main {{
            flex: 1;
            display: flex;
            flex-direction: column;
            padding: 0;
        }}

        .header-row {{
            background: #242424;
            border-bottom: 1px solid #333;
            padding: 28px 32px 24px;
        }}
        .header-row h1 {{
            font-size: 22px;
            font-weight: 600;
            color: #e8e8e8;
            margin-bottom: 6px;
        }}
        .header-row p {{
            color: #888;
            font-size: 14px;
            line-height: 1.5;
        }}

        .detail-bar {{
            display: flex;
            background: #222;
            border-bottom: 1px solid #333;
        }}
        .detail-cell {{
            flex: 1;
            padding: 16px 32px;
            border-right: 1px solid #333;
        }}
        .detail-cell:last-child {{
            border-right: none;
        }}
        .detail-label {{
            font-size: 10px;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 1.2px;
            color: #666;
            margin-bottom: 4px;
        }}
        .detail-val {{
            font-size: 14px;
            color: #ccc;
            font-family: "SF Mono", "Consolas", "Liberation Mono", Menlo, monospace;
            font-size: 13px;
        }}
        .detail-val.warn {{
            color: #c0392b;
            font-weight: 600;
        }}

        .score-box {{
            display: inline-flex;
            align-items: baseline;
            gap: 8px;
        }}
        .score-num {{
            font-size: 22px;
            font-weight: 700;
            font-family: "SF Mono", Consolas, monospace;
        }}
        .score-tag {{
            font-size: 10px;
            font-weight: 700;
            letter-spacing: 1px;
            text-transform: uppercase;
            padding: 2px 6px;
            border-radius: 2px;
        }}
        .score-tag.crit {{ background: #c0392b; color: #fff; }}
        .score-tag.high {{ background: #d35400; color: #fff; }}
        .score-tag.med {{ background: #7f8c00; color: #fff; }}

        .content {{
            padding: 24px 32px;
            flex: 1;
        }}

        .section {{
            margin-bottom: 20px;
        }}
        .section-head {{
            font-size: 12px;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 1px;
            color: #777;
            margin-bottom: 10px;
            padding-bottom: 6px;
            border-bottom: 1px solid #333;
        }}

        table {{
            width: 100%;
            border-collapse: collapse;
            font-size: 13px;
        }}
        th {{
            text-align: left;
            padding: 8px 12px;
            font-size: 11px;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.8px;
            color: #666;
            background: #1e1e1e;
            border-bottom: 1px solid #333;
        }}
        td {{
            padding: 9px 12px;
            border-bottom: 1px solid #2a2a2a;
            color: #aaa;
        }}
        .mono {{
            font-family: "SF Mono", Consolas, monospace;
            font-size: 12px;
            color: #8ab4f8;
        }}
        .right {{ text-align: right; }}
        td.right {{
            color: #c0392b;
            font-weight: 600;
        }}

        .sev {{
            display: inline-block;
            padding: 1px 6px;
            font-size: 10px;
            font-weight: 700;
            letter-spacing: 0.5px;
            border-radius: 2px;
        }}
        .sev.critical {{ background: #5c1a1a; color: #f87171; }}
        .sev.high {{ background: #5c2d0e; color: #fb923c; }}
        .sev.medium {{ background: #4a3d0a; color: #fbbf24; }}
        .sev.low {{ background: #14412a; color: #4ade80; }}

        .ref-row {{
            background: #222;
            border-top: 1px solid #333;
            padding: 14px 32px;
            display: flex;
            align-items: center;
            justify-content: space-between;
        }}
        .ref-label {{
            font-size: 11px;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 1px;
            color: #666;
        }}
        .ref-val {{
            font-family: "SF Mono", Consolas, monospace;
            font-size: 12px;
            color: #8ab4f8;
        }}

        .footer {{
            background: #1a1a1a;
            border-top: 1px solid #333;
            padding: 12px 32px;
            font-size: 12px;
            color: #555;
            text-align: center;
        }}
    </style>
</head>
<body>
    <div class="topbar">
        <span class="topbar-left">REQUEST BLOCKED</span>
        <span class="topbar-right">Bastion WAF &mdash; {timestamp}</span>
    </div>

    <div class="main">
        <div class="header-row">
            <h1>403 &mdash; Forbidden</h1>
            <p>This request was flagged as malicious and has been rejected. No data was forwarded to the upstream application.</p>
        </div>

        <div class="detail-bar">
            <div class="detail-cell">
                <div class="detail-label">Reason</div>
                <div class="detail-val warn">{reason}</div>
            </div>
            <div class="detail-cell">
                <div class="detail-label">Client IP</div>
                <div class="detail-val">{client_ip or "N/A"}</div>
            </div>
            <div class="detail-cell">
                <div class="detail-label">Anomaly Score</div>
                <div class="score-box">
                    <span class="score-num">{anomaly_score}</span>
                    <span class="score-tag {score_cls}">{"CRITICAL" if anomaly_score >= 8 else "HIGH" if anomaly_score >= 5 else "MEDIUM"}</span>
                </div>
            </div>
        </div>

        <div class="content">
            {rules_section}
        </div>

        <div class="ref-row">
            <span class="ref-label">Incident ID</span>
            <span class="ref-val">{incident_id}</span>
        </div>
    </div>

    <div class="footer">
        If this is a false positive, contact your administrator with the incident ID above.
    </div>
</body>
</html>"""
