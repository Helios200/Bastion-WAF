# OWASP ZAP Baseline Notes

## Running OWASP ZAP Baseline Scan

### Prerequisites
- Docker with OWASP ZAP image
- WAF targets running

### Quick Start

```bash
# Run baseline scan against unprotected app
docker run -v $(pwd):/zap/wrk:rw --rm -t owasp/zap2docker-baseline \
  zap-baseline.py -t http://localhost:3000 -r report_unprotected.html

# Run against ModSecurity WAF
docker run -v $(pwd):/zap/wrk:rw --rm -t owasp/zap2docker-baseline \
  zap-baseline.py -t http://localhost:8081 -r report_modsecurity.html

# Run against Custom WAF
docker run -v $(pwd):/zap/wrk:rw --rm -t owasp/zap2docker-baseline \
  zap-baseline.py -t http://localhost:8082 -r report_custom_waf.html
```

### What Baseline Scan Does
1. Passive scanning (no attacks)
2. Spider crawling (explores application)
3. Passive checks for common vulnerabilities
4. Generates HTML report with findings

### Expected Results

#### Unprotected (OWASP Juice Shop)
- Multiple vulnerabilities found
- SQL Injection vulnerabilities
- XSS vulnerabilities
- Security headers missing
- Authentication bypass potential

#### ModSecurity WAF
- Reduced vulnerability count
- Blocked malicious payloads
- Some false positives possible
- Legitimate issues may still appear

#### Custom WAF
- Similar reduction as ModSecurity
- Focus on SQLi and XSS detection
- May have different coverage

## Automated Testing vs OWASP ZAP

### Automated Script (attack_script.py)
- Fast, focused testing
- Specific payload coverage
- Easy to customize payloads
- No installation required

### OWASP ZAP Baseline
- Comprehensive vulnerability assessment
- Passive scanning (no harmful payloads)
- Professional reporting
- Industry standard tool
- Better for regulatory compliance

## Recommendations

1. Use automated script for quick testing
2. Use OWASP ZAP for comprehensive assessment
3. Compare results across all three targets
4. Document findings in final report
