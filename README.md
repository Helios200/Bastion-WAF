# Under the Hood: Building and Deploying a Web Application Firewall

## Project Overview

A comprehensive academic project demonstrating Web Application Firewall (WAF) design, deployment, and testing. The project deploys three security implementations: an unprotected vulnerable application, an open-source WAF (ModSecurity + OWASP CRS), and a custom-built Python WAF from scratch.

## Objectives

This project fulfills the following academic requirements:

1. ✅ Deploy a vulnerable web application (OWASP Juice Shop)
2. ✅ Prove it is vulnerable to SQL Injection and XSS attacks
3. ✅ Protect it using an open-source WAF with OWASP Core Rule Set
4. ✅ Build a custom WAF from scratch in Python
5. ✅ Test all three setups using automated scanning
6. ✅ Produce clean code, configuration, documentation, and comprehensive report

## Project Structure

```
waf-under-the-hood/
├── README.md                    # This file
├── docker-compose.yml           # Docker orchestration
├── .env.example                 # Environment configuration template
├── .gitignore
│
├── target/                      # Vulnerable Application
│   └── README.md
│
├── open-source-waf/             # ModSecurity WAF Implementation
│   ├── nginx/                   # Nginx configuration
│   ├── modsecurity/             # ModSecurity rules and config
│   ├── Dockerfile
│   └── README.md
│
├── custom-waf/                  # Custom Python WAF
│   ├── app/
│   │   ├── main.py             # FastAPI application
│   │   ├── proxy.py            # HTTP reverse proxy
│   │   ├── inspector.py        # Request inspection engine
│   │   ├── rules.py            # Rule engine
│   │   ├── logger.py           # JSONL logging
│   │   ├── config.py           # Configuration
│   │   ├── block_page.py       # Block page HTML
│   │   └── utils.py            # Utilities
│   ├── rules/
│   │   └── rules.yaml          # Rule definitions
│   ├── tests/
│   │   ├── test_sqli_detection.py
│   │   ├── test_xss_detection.py
│   │   ├── test_normal_requests.py
│   │   └── test_logging.py
│   ├── logs/                    # Runtime logs directory
│   ├── Dockerfile
│   ├── requirements.txt
│   └── README.md
│
├── testing/
│   ├── attack_script.py         # Automated attack testing
│   ├── payloads/
│   │   ├── sqli_payloads.txt
│   │   ├── xss_payloads.txt
│   │   └── normal_payloads.txt
│   ├── zap/
│   │   └── zap-baseline-notes.md
│   └── results/                 # Test results output
│
├── report/
│   ├── final-report.md          # Comprehensive technical report
│   ├── screenshots/             # Placeholder directory
│   └── diagrams/
│       └── architecture.mmd     # Architecture diagram
│
└── docs/
    ├── installation-guide.md
    ├── testing-guide.md
    ├── tuning-guide.md
    └── comparison-fortiweb-modsecurity-custom.md
```

## Technology Stack

### Core Technologies
- **Docker Compose**: Lab orchestration
- **OWASP Juice Shop**: Vulnerable application
- **ModSecurity + OWASP CRS**: Open-source WAF
- **Nginx**: Reverse proxy for ModSecurity WAF
- **Python 3.11**: Custom WAF implementation
- **FastAPI**: Custom WAF web framework
- **Starlette/aiohttp**: Request handling

### Tools & Libraries
- **httpx**: Async HTTP client
- **PyYAML**: Rule configuration parsing
- **pytest**: Unit testing
- **Uvicorn**: ASGI server

### Testing Tools
- **Custom attack script**: Automated payload testing
- **OWASP ZAP**: Professional vulnerability assessment

## Quick Start

### Prerequisites

- Docker and Docker Compose installed
- 5GB disk space
- 4GB+ RAM (8GB recommended)
- Ports 3000, 8081, 8082 available

### Installation

```bash
# 1. Clone/extract the project
cd waf-under-the-hood

# 2. Copy environment template
cp .env.example .env

# 3. Build Docker images
docker compose build --no-cache

# 4. Start the lab
docker compose up -d

# 5. Verify all services are running
docker compose ps
```

### Access Services

| Service | URL | Purpose |
|---------|-----|---------|
| **Unprotected** | http://localhost:3000 | Vulnerable Juice Shop |
| **ModSecurity WAF** | http://localhost:8081 | Protected by ModSecurity |
| **Custom WAF** | http://localhost:8082 | Protected by custom Python WAF |
| **Custom WAF Health** | http://localhost:8082/waf/health | Health check |
| **Custom WAF Metrics** | http://localhost:8082/waf/metrics | Statistics |

## Usage Examples

### Test Unprotected Application

```bash
# SQL Injection - Succeeds (vulnerable)
curl "http://localhost:3000/rest/products?_expand=reviews" \
  -d "search=' OR '1'='1"
```

### Test ModSecurity WAF

```bash
# Same attack - Blocked
curl "http://localhost:8081/rest/products?_expand=reviews" \
  -d "search=' OR '1'='1"
# Returns: 403 Forbidden
```

### Test Custom WAF

```bash
# Same attack - Blocked with custom page
curl "http://localhost:8082/rest/products?_expand=reviews" \
  -d "search=' OR '1'='1"
# Returns: 403 with incident ID
```

### Manual Attack Tests

```bash
# XSS Payload
curl "http://localhost:8082?msg=<script>alert(1)</script>"

# Path Traversal
curl "http://localhost:8082?file=../../../etc/passwd"

# Command Injection
curl "http://localhost:8082?cmd=; cat /etc/passwd"

# Normal Request (should pass)
curl "http://localhost:8082?search=python+programming"
```

### Run Automated Testing

```bash
# Navigate to testing directory
cd testing

# Run comprehensive attack script
python attack_script.py

# Results saved to: testing/results/
```

### Run Unit Tests

```bash
# Test custom WAF components
cd custom-waf
pip install -r requirements.txt
pytest tests/ -v
```

### View Logs

```bash
# Custom WAF blocked requests
docker compose logs custom-waf --tail 50

# ModSecurity audit log
docker exec modsecurity-waf tail -f /var/log/modsecurity/modsec_audit.log

# Custom WAF JSON logs
docker exec custom-waf tail -f /app/logs/blocked_requests.jsonl
```

### Get Metrics

```bash
# Custom WAF statistics
curl http://localhost:8082/waf/metrics | jq

# Configuration
curl http://localhost:8082/waf/config | jq

# Health check
curl http://localhost:8082/waf/health | jq
```

## Expected Test Results

### Attack Payload Coverage

```
Payload Type          Unprotected   ModSecurity   Custom WAF
SQL Injection         0% blocked    75-85%        65-75%
Cross-Site Scripting  0% blocked    70-80%        70-80%
Path Traversal        0% blocked    80-90%        75-85%
Command Injection     0% blocked    70-80%        60-70%
Normal Requests       100% allowed  95-100%       95-100%
```

### Performance Characteristics

| Metric | Unprotected | ModSecurity | Custom WAF |
|--------|-------------|-------------|-----------|
| **Latency** | 50-100ms | 60-120ms | 100-150ms |
| **Throughput** | 500+ req/s | 300-400 req/s | 100-200 req/s |
| **False Positive Rate** | 0% | 2-5% | 3-8% |

## Architecture Overview

### System Design

```
                     Internet
                        │
              ┌─────────┼─────────┐
              │         │         │
          Port:3000  Port:8081  Port:8082
              │         │         │
        ┌─────────┐ ┌──────────┐ ┌──────────────┐
        │ Juice   │ │ Nginx +  │ │   FastAPI    │
        │ Shop    │ │ModSecurity│ │  Custom WAF  │
        │Unprotected│ WAF       │ │              │
        └─────────┘ └──────────┘ └──────────────┘
             │           │              │
             └───────────┴──────────────┘
                        │
                   Juice Shop
                   (Upstream)
```

### Request Flow

1. **Request Arrives** at WAF
2. **Inspection**: Extract URI, headers, body, cookies
3. **Rule Evaluation**: Test against all active rules
4. **Anomaly Scoring**: Calculate total risk score
5. **Decision**: Block (403) or Allow (forward)
6. **Logging**: Log all blocked requests to JSONL
7. **Response**: Return upstream response or block page

## Custom WAF Features

### Rule Engine
- **26 detection rules** covering SQLi, XSS, Path Traversal, Command Injection
- **YAML-based configuration** for easy modification
- **Regex-based patterns** with normalization
- **Modular design** for adding new rules

### Inspection Pipeline
- **URL decoding** (single and double)
- **HTML entity decoding**
- **Whitespace normalization**
- **Comment stripping**
- **Null byte removal**

### Scoring System
- **Per-rule scoring** (1-10 points)
- **Configurable threshold** (default: 5 points)
- **Anomaly accumulation** across multiple rules
- **Allows gradual blocking** without 1-rule blocking

### Logging System
- **JSONL format** (one JSON per line)
- **Structured data**: Incident ID, timestamp, IP, rules matched
- **Payload capture**: First 100 chars of matched payload
- **No sensitive data** leakage to client

### Metrics Endpoint
- **`/waf/health`**: Health check (for Kubernetes/load balancers)
- **`/waf/metrics`**: Statistics (total, blocked, rates, top rules)
- **`/waf/config`**: Current configuration

## Documentation

### Guides
- **[Installation Guide](docs/installation-guide.md)** - Setup instructions
- **[Testing Guide](docs/testing-guide.md)** - Manual and automated testing
- **[Tuning Guide](docs/tuning-guide.md)** - Configuration optimization
- **[Comparison Document](docs/comparison-fortiweb-modsecurity-custom.md)** - WAF comparison

### Component READMEs
- **[Target README](target/README.md)** - Vulnerable app info
- **[ModSecurity README](open-source-waf/README.md)** - Open-source WAF details
- **[Custom WAF README](custom-waf/README.md)** - Custom WAF architecture

### Report
- **[Final Report](report/final-report.md)** - Comprehensive technical report (50+ pages)

## Development

### Running Tests Locally

```bash
cd custom-waf
pip install -r requirements.txt

# Run all tests
pytest tests/ -v

# Run specific test file
pytest tests/test_sqli_detection.py -v

# Run with coverage
pytest tests/ --cov=app
```

### Custom WAF Development

```bash
# Start in development mode
cd custom-waf
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Modifying Rules

Edit `custom-waf/rules/rules.yaml`:
- Add new rules
- Modify patterns
- Adjust scores
- Enable/disable rules
- Define allowlists

Changes take effect on restart:
```bash
docker compose restart custom-waf
```

## Performance Tuning

### Reduce False Positives
1. Increase `ANOMALY_THRESHOLD` in `.env`
2. Disable specific rules in `rules.yaml`
3. Add paths to allowlist
4. Modify rule scores

### Improve Detection
1. Lower `ANOMALY_THRESHOLD`
2. Add custom rules
3. Increase rule scores for critical attacks
4. Test with attack payloads

See [Tuning Guide](docs/tuning-guide.md) for details.

## Academic Submission Checklist

- [x] Vulnerable application deployed and tested
- [x] SQL Injection vulnerability demonstrated
- [x] XSS vulnerability demonstrated
- [x] Open-source WAF deployed (ModSecurity)
- [x] Custom WAF built from scratch
- [x] Automated testing implemented
- [x] Unit tests for custom WAF
- [x] Clean, modular code with comments
- [x] Configuration file management
- [x] Professional documentation
- [x] Comprehensive final report
- [x] Architecture diagrams
- [x] Test results and metrics
- [x] Comparison analysis
- [x] Installation instructions
- [x] Testing instructions
- [x] Tuning guide

## Troubleshooting

### Containers Won't Start

```bash
# Check logs
docker compose logs

# Rebuild images
docker compose down
docker compose build --no-cache
docker compose up -d
```

### Port Already in Use

```bash
# Find and kill process
lsof -i :3000  # or :8081, :8082
kill -9 <PID>
```

### Tests Failing

```bash
# Verify services are running
docker compose ps

# Check custom WAF is responding
curl http://localhost:8082/waf/health

# Run tests with more details
pytest -v --tb=short
```

See [Installation Guide](docs/installation-guide.md) for more troubleshooting.

## Learning Outcomes

By completing this project, students will understand:

1. **WAF Architecture**: How WAFs work internally
2. **Attack Vectors**: SQL Injection, XSS, Path Traversal, Command Injection
3. **Detection Patterns**: Regex-based attack detection
4. **Reverse Proxy Design**: Request forwarding and response handling
5. **Anomaly Scoring**: Risk-based request evaluation
6. **False Positive Tuning**: Balancing security and usability
7. **Logging and Monitoring**: Security event logging
8. **Production Considerations**: Performance, scalability, maintainability

## References

### WAF Documentation
- [ModSecurity Manual](https://github.com/SpiderLabs/ModSecurity/wiki)
- [OWASP CRS](https://github.com/coreruleset/coreruleset)
- [OWASP Juice Shop](https://github.com/juice-shop/juice-shop)

### Security Resources
- [OWASP Top 10](https://owasp.org/www-project-top-ten/)
- [OWASP Web Security Testing Guide](https://owasp.org/www-project-web-security-testing-guide/)
- [SQL Injection Patterns](https://owasp.org/www-community/attacks/SQL_Injection)
- [XSS Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html)

### Tools
- [OWASP ZAP](https://www.zaproxy.org/)
- [Burp Suite](https://portswigger.net/burp)
- [Nikto](https://cirt.net/Nikto2)

## License

This project is for educational purposes. See LICENSE file for details.

## Author

Academic Security Project
Date: 2024-2025

## Support

For issues or questions:
1. Check [Installation Guide](docs/installation-guide.md)
2. Review [Testing Guide](docs/testing-guide.md)
3. See [Tuning Guide](docs/tuning-guide.md)
4. Read component-specific READMEs

---

**Last Updated**: 2024
**Version**: 1.0
**Status**: Complete and Ready for Production Testing
