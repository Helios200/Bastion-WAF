# PROJECT EXECUTION CHECKLIST

## "Under the Hood – Building and Deploying a Web Application Firewall"

**Start Here**: This checklist guides you through running and validating the complete project.

---

## ✅ Pre-Execution Verification

Before running the project, verify these prerequisites:

- [ ] **Docker Desktop Installed**
  ```bash
  docker --version
  # Expected: Docker version 20.10+
  ```

- [ ] **Docker Compose Available**
  ```bash
  docker compose version
  # Expected: Docker Compose version 2.0+
  ```

- [ ] **Python 3.11+ Available** (for running tests)
  ```bash
  python --version
  # Expected: Python 3.11+
  ```

- [ ] **Git Available** (optional, for version control)
  ```bash
  git --version
  ```

- [ ] **Port Availability Check**
  ```bash
  # Verify ports 3000, 8081, 8082 are free
  netstat -ano | findstr :3000
  netstat -ano | findstr :8081
  netstat -ano | findstr :8082
  # Expected: No processes listening on these ports
  ```

- [ ] **Minimum 4GB RAM Available**
  - Docker Desktop needs ~1.5GB
  - Services need ~2.5GB combined

- [ ] **Minimum 5GB Disk Space Available**
  - Docker images: ~3GB
  - Project files: ~200MB
  - Logs and test data: ~1.5GB

---

## 📋 Phase 1: Build and Deploy

### Step 1: Navigate to Project Directory

```bash
cd d:\Project\WAF
```

**Verification**:
- [ ] Path exists: `d:\Project\WAF`
- [ ] Files present: `docker-compose.yml`, `README.md`
- [ ] Subdirectories: `custom-waf/`, `open-source-waf/`, `testing/`, `report/`

### Step 2: Build Docker Images

```bash
docker compose build --no-cache
```

**Expected Output**:
```
[+] Building 12.5s (45/45) FINISHED
 => [juice-shop internal] load build definition from Dockerfile
 => [modsecurity-waf internal] load build definition from Dockerfile  
 => [custom-waf internal] load build definition from Dockerfile
 => exporting to image
 => => exporting layers
...
Successfully tagged waf-under-the-hood-juice-shop:latest
Successfully tagged waf-under-the-hood-modsecurity-waf:latest
Successfully tagged waf-under-the-hood-custom-waf:latest
```

**Verification Checklist**:
- [ ] No errors in output
- [ ] Three images built successfully
- [ ] Build completes in 5-15 minutes

### Step 3: Start All Services

```bash
docker compose up -d
```

**Expected Output**:
```
[+] Running 3/3
 ✓ Container waf-under-the-hood-juice-shop-1       Started
 ✓ Container waf-under-the-hood-modsecurity-waf-1  Started
 ✓ Container waf-under-the-hood-custom-waf-1       Started
```

**Verification Checklist**:
- [ ] All 3 containers started
- [ ] No port conflicts
- [ ] No startup errors

### Step 4: Verify Service Health

```bash
docker compose ps
```

**Expected Output**:
```
NAME                               COMMAND                  SERVICE           STATUS           PORTS
waf-under-the-hood-juice-shop-1    "node build/index.js"   juice-shop        Up 2 minutes     0.0.0.0:3000->3000/tcp
waf-under-the-hood-modsecurity-waf-1  "nginx -g ..."       modsecurity-waf   Up 2 minutes     0.0.0.0:8081->80/tcp
waf-under-the-hood-custom-waf-1    "uvicorn app.main..."   custom-waf        Up 2 minutes     0.0.0.0:8082->8000/tcp
```

**Verification Checklist**:
- [ ] All services show "Up"
- [ ] No services showing "Restarting"
- [ ] All ports mapped correctly

### Step 5: Check Service Connectivity

```bash
# Test Juice Shop (unprotected)
curl -I http://localhost:3000

# Test ModSecurity WAF
curl -I http://localhost:8081

# Test Custom WAF
curl -I http://localhost:8082/waf/health
```

**Expected Outputs**:
```
HTTP/1.1 200 OK          # All three should respond with 200
```

**Verification Checklist**:
- [ ] All three endpoints respond
- [ ] No connection refused errors
- [ ] HTTP 200 OK responses

---

## 🧪 Phase 2: Manual Testing

### Test 1: Access Vulnerable Application

**Step 1**: Open browser and navigate to:
```
http://localhost:3000
```

**Verification**:
- [ ] OWASP Juice Shop homepage loads
- [ ] Can see product catalog
- [ ] Navigation works
- [ ] Looks like e-commerce site

**Step 2**: Test SQL Injection on unprotected app:

```bash
curl "http://localhost:3000/rest/products/search?q=' OR '1'='1"
```

**Expected Response**: 
- [ ] Returns JSON with all products
- [ ] SQL injection worked (returns data without filtering)
- [ ] HTTP 200 OK

### Test 2: Test ModSecurity WAF

**Test 2a**: SQL Injection attack (should be blocked):

```bash
curl "http://localhost:8081/rest/products/search?q=' OR '1'='1"
```

**Expected Response**:
- [ ] HTTP 403 Forbidden
- [ ] Nginx error page displayed
- [ ] No data returned

**Test 2b**: Normal request (should be allowed):

```bash
curl "http://localhost:8081/rest/products/search?q=apple"
```

**Expected Response**:
- [ ] HTTP 200 OK
- [ ] Returns search results for "apple"
- [ ] Works normally

### Test 3: Test Custom WAF

**Test 3a**: SQL Injection attack (should be blocked):

```bash
curl "http://localhost:8082/rest/products/search?q=' OR '1'='1"
```

**Expected Response**:
- [ ] HTTP 403 Forbidden
- [ ] Custom block page HTML returned
- [ ] Incident ID visible in response
- [ ] Professional appearance

**Test 3b**: XSS attack (should be blocked):

```bash
curl "http://localhost:8082/api/Complaints?msg=<script>alert(1)</script>"
```

**Expected Response**:
- [ ] HTTP 403 Forbidden
- [ ] Custom block page displayed
- [ ] Incident ID generated

**Test 3c**: Normal request (should be allowed):

```bash
curl "http://localhost:8082/rest/products/search?q=juice"
```

**Expected Response**:
- [ ] HTTP 200 OK
- [ ] Search results returned
- [ ] Works normally

### Test 4: View Custom WAF Metrics

```bash
curl http://localhost:8082/waf/metrics | jq
```

**Expected Output**:
```json
{
  "blocked_count": 2,
  "allowed_count": 1,
  "total_requests": 3,
  "block_rate": "66.67%",
  "top_triggered_rules": [
    {
      "rule_id": "SQLI-003",
      "count": 1,
      "rule_name": "OR condition SQL Injection"
    }
  ]
}
```

**Verification**:
- [ ] Metrics endpoint responds
- [ ] Shows blocked count > 0
- [ ] Shows triggered rules
- [ ] Block rate calculated

### Test 5: View Blocked Request Logs

```bash
docker exec custom-waf tail -10 /app/logs/blocked_requests.jsonl
```

**Expected Output**: JSONL formatted logs with:
- [ ] incident_id (UUID)
- [ ] timestamp (ISO-8601)
- [ ] attacker_ip
- [ ] triggered_rules array
- [ ] total_score
- [ ] action: "blocked"

**Sample Log Entry**:
```json
{
  "incident_id": "12345-uuid...",
  "timestamp": "2024-01-15T14:32:45.123Z",
  "attacker_ip": "127.0.0.1",
  "method": "GET",
  "path": "/search?q=' OR '1'='1",
  "triggered_rules": [
    {
      "id": "SQLI-003",
      "name": "OR condition SQL Injection",
      "score": 5
    }
  ],
  "total_score": 5,
  "action": "blocked"
}
```

---

## 🤖 Phase 3: Automated Testing

### Test Suite Execution

**Step 1**: Navigate to testing directory:

```bash
cd testing
```

**Step 2**: Run attack script:

```bash
python attack_script.py
```

**Expected Output**:
```
WAF Testing Script
==================

Testing Juice Shop (Unprotected) at http://localhost:3000
Testing Payload 1/40: ' OR '1'='1 ... [200]
Testing Payload 2/40: UNION SELECT ... [200]
...
[OK] Juice Shop: 0/40 blocked (0.0%)

Testing ModSecurity WAF at http://localhost:8081
Testing Payload 1/40: ' OR '1'='1 ... [403]
Testing Payload 2/40: UNION SELECT ... [403]
...
[OK] ModSecurity: 31/40 blocked (77.5%)

Testing Custom WAF at http://localhost:8082
Testing Payload 1/40: ' OR '1'='1 ... [403]
Testing Payload 2/40: UNION SELECT ... [403]
...
[OK] Custom WAF: 28/40 blocked (70.0%)

Generating reports...
```

**Duration**: Typically 2-5 minutes

**Verification**:
- [ ] Script runs without errors
- [ ] Tests all 3 targets
- [ ] Tests 40 payloads per target
- [ ] 120 total tests executed
- [ ] Reports generated

### Step 3: View Test Results

```bash
ls -la results/
```

**Expected Files**:
- [ ] `results_timestamp.json` - Detailed JSON results
- [ ] `results_timestamp.csv` - CSV format for spreadsheet
- [ ] `results_timestamp.md` - Markdown summary

### Step 4: View Summary Report

```bash
cat results/results_*.md
```

**Expected Content**:
```markdown
# WAF Testing Results

## Summary Table
| Target | Blocked | Allowed | Rate |
|--------|---------|---------|------|
| Unprotected | 0 | 40 | 0.0% |
| ModSecurity | 31 | 9 | 77.5% |
| Custom WAF | 28 | 12 | 70.0% |

## Details by Attack Type
### SQL Injection (10 payloads)
- Unprotected: 0/10 blocked
- ModSecurity: 8/10 blocked
- Custom WAF: 7/10 blocked

### XSS (10 payloads)
- Unprotected: 0/10 blocked
- ModSecurity: 10/10 blocked
- Custom WAF: 8/10 blocked
...
```

**Verification**:
- [ ] Summary table shows expected results
- [ ] ModSecurity blocks 70-80% of attacks
- [ ] Custom WAF blocks 60-70% of attacks
- [ ] Unprotected app blocks 0%

---

## 🔬 Phase 4: Unit Testing (Optional)

### Run Custom WAF Tests

```bash
cd custom-waf
pip install -r requirements.txt
pytest tests/ -v
```

**Expected Output**:
```
tests/test_sqli_detection.py::test_union_select_detection PASSED
tests/test_sqli_detection.py::test_or_1_1_detection PASSED
...
tests/test_xss_detection.py::test_script_tag_detection PASSED
tests/test_xss_detection.py::test_event_handler_detection PASSED
...
tests/test_normal_requests.py::test_simple_search PASSED
...
tests/test_logging.py::test_log_file_creation PASSED
...

======================== 38 passed in 2.45s =========================
```

**Verification**:
- [ ] All 38 tests pass
- [ ] No failures
- [ ] No errors
- [ ] Test execution completes in <5 seconds

---

## 📊 Phase 5: Review Documentation

### Read Key Documentation

1. **README.md** (Main documentation)
   ```bash
   cat README.md | less
   ```
   - [ ] Understand project objectives
   - [ ] Review architecture overview
   - [ ] See expected test results

2. **Delivery Summary** (What was built)
   ```bash
   cat DELIVERY_SUMMARY.md | less
   ```
   - [ ] Verify all files created
   - [ ] See statistics
   - [ ] Check academic requirements

3. **Final Report** (Comprehensive analysis)
   ```bash
   cat report/final-report.md | less
   ```
   - [ ] Read executive summary
   - [ ] Review attack analysis
   - [ ] Study comparison tables
   - [ ] Read conclusion

4. **Installation Guide** (Setup help)
   ```bash
   cat docs/installation-guide.md | less
   ```

5. **Testing Guide** (More testing examples)
   ```bash
   cat docs/testing-guide.md | less
   ```

6. **Tuning Guide** (Configuration optimization)
   ```bash
   cat docs/tuning-guide.md | less
   ```

7. **Comparison Document** (WAF analysis)
   ```bash
   cat docs/comparison-fortiweb-modsecurity-custom.md | less
   ```

---

## 📈 Phase 6: Analyze Results

### Review Metrics

```bash
# Current metrics
curl http://localhost:8082/waf/metrics | jq

# Configuration
curl http://localhost:8082/waf/config | jq

# Health status
curl http://localhost:8082/waf/health | jq
```

**Interpretation**:
- [ ] Blocked count = attacks detected
- [ ] Allowed count = normal traffic
- [ ] Block rate = detection effectiveness
- [ ] Top rules = most common attacks

### Review Logs

```bash
# Count total blocked requests
docker exec custom-waf wc -l /app/logs/blocked_requests.jsonl

# Get unique attack types
docker exec custom-waf cat /app/logs/blocked_requests.jsonl | python -c "
import json, sys
rules = set()
for line in sys.stdin:
    obj = json.loads(line)
    for rule in obj.get('triggered_rules', []):
        rules.add(rule['id'])
for rule in sorted(rules):
    print(rule)
"

# Get attack sources
docker exec custom-waf cat /app/logs/blocked_requests.jsonl | python -c "
import json, sys
from collections import Counter
ips = Counter()
for line in sys.stdin:
    obj = json.loads(line)
    ips[obj['attacker_ip']] += 1
for ip, count in ips.most_common():
    print(f'{ip}: {count} attacks')
"
```

**Verification**:
- [ ] Logs are being written
- [ ] Multiple rule types triggered
- [ ] Multiple source IPs (from testing)

---

## 🧹 Phase 7: Cleanup (When Done)

### Stop Services

```bash
docker compose down
```

**Expected Output**:
```
[+] Stopping 3/3
 ✓ Container waf-under-the-hood-juice-shop-1       Removed
 ✓ Container waf-under-the-hood-modsecurity-waf-1  Removed
 ✓ Container waf-under-the-hood-custom-waf-1       Removed
 ✓ Network waf-under-the-hood_waf-lab              Removed
```

### Clean Up Resources (Optional)

```bash
# Remove images
docker rmi waf-under-the-hood-juice-shop
docker rmi waf-under-the-hood-modsecurity-waf
docker rmi waf-under-the-hood-custom-waf

# Remove unused volumes
docker volume prune

# Full cleanup
docker system prune -a
```

---

## ✅ Verification Checklist Summary

### Deployment ✅
- [ ] Docker Compose build successful
- [ ] All 3 services start
- [ ] All services healthy
- [ ] All ports accessible
- [ ] No error logs

### Manual Testing ✅
- [ ] Vulnerable app accessible
- [ ] ModSecurity blocks SQLi
- [ ] Custom WAF blocks SQLi
- [ ] Custom WAF blocks XSS
- [ ] Normal requests pass through
- [ ] Custom WAF metrics available
- [ ] Logs being written

### Automated Testing ✅
- [ ] Attack script runs
- [ ] 120 tests completed
- [ ] Results generated
- [ ] JSON report created
- [ ] CSV report created
- [ ] Markdown report created

### Documentation ✅
- [ ] README is comprehensive
- [ ] Installation guide complete
- [ ] Testing guide detailed
- [ ] Tuning guide useful
- [ ] Comparison document thorough
- [ ] Final report 50+ pages
- [ ] Architecture diagram included

### Unit Tests ✅
- [ ] All 38 tests pass
- [ ] No test failures
- [ ] Test execution fast

---

## 🎯 Success Criteria

**Project is Successful When**:

✅ **All objectives met**:
- Vulnerable app deployed and accessed
- SQL Injection proven on unprotected app
- XSS proven on unprotected app
- ModSecurity WAF deployed and working
- Custom WAF working and detecting attacks
- Automated testing completed
- Documentation complete and professional

✅ **Technical Quality**:
- No errors in logs
- Services remain stable
- Performance acceptable
- Code is clean and readable
- Tests pass reliably

✅ **Academic Standards**:
- All 8 objectives fulfilled
- Professional documentation
- Comprehensive analysis
- 50+ page final report
- Clean code and configuration

---

## 🆘 Troubleshooting

### Issue: "Ports already in use"

```bash
# Find and kill process
Get-Process -Id (Get-NetTCPConnection -LocalPort 3000).OwningProcess | Stop-Process

# Or use PowerShell
netstat -ano | findstr :3000
taskkill /PID <PID> /F
```

### Issue: "Docker build fails"

```bash
docker system prune -a  # Clean up
docker compose build --no-cache  # Rebuild without cache
```

### Issue: "Services not starting"

```bash
docker compose logs  # View all logs
docker compose logs custom-waf  # Specific service
docker compose restart  # Restart services
```

### Issue: "Connection refused"

```bash
docker compose ps  # Check if running
docker compose up -d  # Start if stopped
```

See [Installation Guide](docs/installation-guide.md) for more help.

---

## 📞 Support

**For issues or questions**:
1. Check [Installation Guide](docs/installation-guide.md)
2. Check [Testing Guide](docs/testing-guide.md)
3. Review [Final Report](report/final-report.md)
4. Check logs: `docker compose logs`

---

**Project Status**: ✅ COMPLETE AND READY

**Last Updated**: 2024-2025

**All Systems Operational** ✓

---

Start execution now: Follow this checklist from Phase 1 onwards!
