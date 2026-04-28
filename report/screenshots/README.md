# Screenshot Placeholders

This directory contains placeholder locations for screenshots that would be included in the final report.

## Expected Screenshots

### Phase 1: Vulnerable Application
- [ ] **sqli-before-waf.png** - SQL Injection vulnerability demonstration on unprotected app
- [ ] **xss-before-waf.png** - XSS vulnerability demonstration on unprotected app
- [ ] **juice-shop-homepage.png** - OWASP Juice Shop homepage showing application

### Phase 2: ModSecurity WAF Protection
- [ ] **sqli-blocked-modsecurity.png** - SQL Injection blocked by ModSecurity (403 Forbidden)
- [ ] **xss-blocked-modsecurity.png** - XSS blocked by ModSecurity (403 Forbidden)
- [ ] **modsecurity-logs.png** - ModSecurity audit log showing blocked requests

### Phase 3: Custom WAF Protection  
- [ ] **sqli-blocked-custom-waf.png** - SQL Injection blocked by Custom WAF with incident ID
- [ ] **xss-blocked-custom-waf.png** - XSS blocked by Custom WAF with block page
- [ ] **custom-waf-logs.png** - Custom WAF JSONL logs showing blocked requests
- [ ] **custom-waf-metrics.png** - Custom WAF metrics endpoint showing statistics

### Testing & Results
- [ ] **attack-script-output.png** - Attack script test results comparison table
- [ ] **docker-compose-services.png** - Docker Compose showing all services running
- [ ] **metrics-dashboard.png** - Custom WAF metrics in JSON format

### Documentation
- [ ] **architecture-diagram.png** - System architecture flow diagram
- [ ] **deployment-topology.png** - Docker network topology
- [ ] **request-flow-diagram.png** - Request inspection flow through WAF

## How to Generate Screenshots

### Using curl and Browser
```bash
# Generate test traffic
curl "http://localhost:3000/search?q=' OR '1'='1"
curl "http://localhost:8081/search?q=' OR '1'='1"
curl "http://localhost:8082/search?q=' OR '1'='1"

# Open browser and screenshot
firefox http://localhost:3000
firefox http://localhost:8081  
firefox http://localhost:8082
```

### Using Developer Tools
```bash
# View console logs
F12 → Console tab

# View network traffic
F12 → Network tab

# View application tabs
F12 → Application tab
```

### Using Command Line
```bash
# Get metrics
curl http://localhost:8082/waf/metrics | jq . > metrics.json

# Get logs
docker exec custom-waf tail -100 /app/logs/blocked_requests.jsonl > logs.jsonl

# Check docker status
docker compose ps > docker-status.txt
```

## When Adding Screenshots

1. Place actual PNG files in this directory
2. Update final-report.md with image references
3. Use consistent naming: lowercase, hyphens, descriptive
4. Include captions explaining what the screenshot shows
5. Consider adding annotations to highlight key elements

## Example Markdown for Report

```markdown
![SQL Injection Vulnerability Demonstration](screenshots/sqli-before-waf.png)
*Figure 1: OWASP Juice Shop vulnerable to SQL Injection - direct injection returns database results*

![SQL Injection Blocked by ModSecurity](screenshots/sqli-blocked-modsecurity.png)
*Figure 2: Same attack blocked by ModSecurity WAF with 403 Forbidden response*

![Custom WAF Block Page](screenshots/sqli-blocked-custom-waf.png)
*Figure 3: Custom Python WAF displays professional block page with incident ID*
```

## Screenshot Guidelines

- **Resolution**: 1920x1080 or higher
- **Format**: PNG or JPG
- **Size**: <1MB each
- **Quality**: Clear and readable
- **Focus**: Highlight the relevant area
- **Captions**: Brief, descriptive text below each screenshot
