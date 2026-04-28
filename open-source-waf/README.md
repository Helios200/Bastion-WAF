# Open-Source WAF - ModSecurity + OWASP CRS

## Overview

This directory contains the open-source WAF implementation using ModSecurity and OWASP Core Rule Set (CRS).

## Architecture

- **nginx**: Web server with reverse proxy capability
- **ModSecurity**: WAF module integrated with nginx
- **OWASP CRS**: Core Rule Set with pre-built detection signatures

## How It Works

1. **Request Arrives** at nginx listening on port 8081
2. **ModSecurity Filter** inspects the request based on configured rules
3. **Rules Evaluation** uses anomaly scoring system
4. **Decision Made**: Block (403) or Allow (forward to upstream)
5. **Audit Log** records blocked requests

## Configuration Files

### modsecurity.conf
Core ModSecurity settings:
- Rule engine mode
- Request/response body limits
- Audit logging configuration

### crs-setup.conf
OWASP CRS tuning:
- Paranoia level (1-4)
- Anomaly score thresholds
- Detection modes

### custom-rules.conf
Custom detection rules for SQL Injection and XSS:
- SQL injection patterns (UNION SELECT, DROP TABLE, OR 1=1)
- XSS patterns (script tags, event handlers, javascript: protocol)
- Anomaly score evaluation

## Key Features

### Paranoia Levels
- **Level 1** (Default): Minimal false positives
- **Level 2** (Configured): Balanced detection
- **Level 3**: Aggressive
- **Level 4**: Maximum coverage with higher FP rate

### Anomaly Scoring
- Each rule adds points to anomaly score
- Default threshold: 5 points
- Request blocked if score ≥ threshold
- Allows gradual blocking without strict 1-rule blocking

### False Positive Handling
- Exclusion rules for legitimate paths
- Content-type based exclusions
- Custom rule disabling per URI

## Testing

```bash
# Test with SQL injection
curl "http://localhost:8081/search?q=1 UNION SELECT *"

# Test with XSS
curl "http://localhost:8081/search?q=<script>alert(1)</script>"

# Normal request (should pass)
curl "http://localhost:8081/"
```

## Performance Considerations

- ModSecurity adds ~5-10% latency per request
- Regex compilation done on nginx startup
- Larger paranoia levels increase processing time
- Rule caching improves performance

## Limitations

- Text-based pattern matching only
- No machine learning based detection
- Requires rule updates manually
- Performance impacts on high-traffic sites
- Not a true WAF (limited geo-blocking, rate limiting, etc.)

## Comparison to Custom WAF

- ModSecurity: Mature, battle-tested, many rules
- Custom WAF: Educational, simpler, easier to debug
- ModSecurity: Better performance for large rule sets
- Custom WAF: More transparent rule logic

## Tuning Guide

### Reducing False Positives
1. Increase paranoia level threshold
2. Disable specific rules for certain paths
3. Add exclusion rules for legitimate patterns
4. Test with real user traffic before blocking

### Improving Detection
1. Lower anomaly score threshold
2. Increase paranoia level
3. Add custom rules for application-specific attacks
4. Combine multiple detection rules

## References

- [ModSecurity Documentation](https://github.com/SpiderLabs/ModSecurity)
- [OWASP CRS](https://github.com/coreruleset/coreruleset)
- [Nginx ModSecurity Module](https://github.com/SpiderLabs/ModSecurity-nginx)
