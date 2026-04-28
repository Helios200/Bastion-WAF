# Tuning Guide

## Understanding Anomaly Scoring

The custom WAF uses anomaly scoring where:
- Each triggered rule adds points to the total score
- Request is blocked if total score ≥ threshold
- Default threshold: 5 points

### Rule Scores

#### High Severity (5-8 points)
- SQL Injection: 5 points
- XSS: 5 points
- Path Traversal: 5 points

#### Critical Severity (8 points)
- DROP TABLE: 8 points
- Reverse Shell: 8 points

#### Medium Severity (3-4 points)
- HTML Encoding Bypass: 3 points
- Alert Function: 4 points

## Tuning Configuration

### Adjust Anomaly Threshold

**Increase threshold to reduce blocking** (fewer false positives):

```bash
# .env or docker-compose.yml
CUSTOM_WAF_ANOMALY_THRESHOLD=10
```

Effect:
- More malicious requests allowed
- Fewer false positives
- Less secure

### Decrease Threshold to Increase Blocking** (more protection):

```bash
CUSTOM_WAF_ANOMALY_THRESHOLD=3
```

Effect:
- More requests blocked
- Higher false positive rate
- More secure

### Change WAF Mode

**Detection-only mode** (no blocking):

```bash
CUSTOM_WAF_MODE=detection-only
```

- All requests forwarded
- All attacks logged
- Use for tuning/testing

**Blocking mode** (default):

```bash
CUSTOM_WAF_MODE=blocking
```

- Matching requests blocked
- Protection active

## Reducing False Positives

### 1. Disable Problematic Rules

Edit `custom-waf/rules/rules.yaml`:

```yaml
- id: XSS-009
  name: HTML Encode Script Bypass
  enabled: false  # Disable this rule
```

### 2. Allowlist Specific Paths

In `rules.yaml`:

```yaml
allowlist:
  paths:
    - "/api/blog"        # Don't inspect blog posts
    - "/upload/images"   # Don't inspect image uploads
    - "/search"          # Allow legitimate searches
```

### 3. Disable Rules for Specific Paths

```yaml
allowlist:
  rules_disabled_for_paths:
    "/forum/post":
      - "XSS-001"        # Allow HTML in forum posts
      - "XSS-007"
    "/api/comment":
      - "SQLI-009"       # Allow SQL comments in comments API
```

### 4. Normalize Carefully

The custom WAF normalizes:
- URL decoding (single and double)
- HTML entity decoding
- Whitespace normalization
- Comment removal

If causing false positives, modify `utils.py:normalize_string()`.

## Improving Detection

### 1. Add Custom Rules

Edit `custom-waf/rules/rules.yaml`:

```yaml
- id: CUSTOM-001
  name: Detect Backdoor Shell
  category: Command Injection
  severity: Critical
  score: 10
  pattern: "(?i)shell_exec|passthru|system\\("
  target:
    - body
    - query
  enabled: true
```

### 2. Increase Rule Score

For critical rules:

```yaml
- id: SQLI-004
  name: SQL DROP TABLE
  score: 10  # Increased from 8
```

### 3. Lower Anomaly Threshold

```bash
CUSTOM_WAF_ANOMALY_THRESHOLD=3
```

### 4. Add Regex Patterns

Improve existing rule patterns in `rules.yaml`:

```yaml
pattern: "(?i)union\\s+(select|all)\\s+(\\*|column)"
```

## Performance Tuning

### 1. Reduce Number of Rules

Some rules have overlapping detection. Remove redundant ones:

```yaml
# If you have both generic and specific rules
- id: XSS-003  # Generic event handler
  enabled: false  # Disable if XSS-001 catches most
```

### 2. Optimize Regex Patterns

Bad: `.*script.*alert.*`
Good: `(?i)<script[^>]*>|alert\\s*\\(`

Avoid:
- `.*` at start/end
- Complex backtracking
- Overlapping patterns

### 3. Disable Request Body Analysis

For APIs that don't need body inspection:

```python
# In inspector.py
def should_bypass(self, path: str, method: str) -> bool:
    # Skip static assets
    if "/api/media" in path:
        return True
```

### 4. Tune Log Level

Production: `INFO`
```bash
LOG_LEVEL=INFO
```

Development: `DEBUG`
```bash
LOG_LEVEL=DEBUG
```

## Monitoring and Alerting

### 1. Check Metrics Regularly

```bash
curl http://localhost:8082/waf/metrics | jq
```

### 2. Monitor False Positives

Run legitimate traffic and count blocked requests:

```bash
docker exec custom-waf wc -l /app/logs/blocked_requests.jsonl
```

Target: <2% block rate for normal traffic

### 3. Review Blocked Requests

```bash
docker exec custom-waf tail -100 /app/logs/blocked_requests.jsonl | \
  python -m json.tool | grep -i "matched_payload"
```

## ModSecurity Tuning

### Paranoia Level

In `open-source-waf/modsecurity/crs-setup.conf`:

```conf
# Level 1: Minimal (default)
setvar:tx.paranoia_level=1

# Level 2: Balanced
setvar:tx.paranoia_level=2

# Level 3: Aggressive
setvar:tx.paranoia_level=3
```

Higher levels = more rules active = more coverage = more FP

### Anomaly Threshold

```conf
setvar:tx.anomaly_score_threshold=5  # Block at 5 points
setvar:tx.anomaly_score_threshold=10 # Block at 10 points
```

### Add ModSecurity Exclusions

In `open-source-waf/modsecurity/custom-rules.conf`:

```
# Skip rule for specific path
SecRule REQUEST_URI "@endsWith /api/blog" \
    "id:6003,\
    phase:1,\
    nolog,\
    pass,\
    ctl:ruleRemoveById=4010"
```

## Testing Tuning Changes

### 1. Test in Detection-Only Mode

```bash
CUSTOM_WAF_MODE=detection-only
# ... run tests ...
# Check logs but no blocking
```

### 2. Compare Results

Before/After:
- Block rate
- False positive rate
- Detection coverage

### 3. Gradual Rollout

1. Deploy to test environment
2. Monitor for 24 hours
3. Collect metrics
4. Adjust if needed
5. Deploy to production

## Best Practices

1. **Start conservative**: Higher threshold, fewer rules
2. **Test thoroughly**: Use attack_script.py
3. **Monitor continuously**: Check metrics daily
4. **Document changes**: Keep change log
5. **Version control**: Commit rule changes
6. **Backup rules**: Save working configurations

## Troubleshooting Tuning

### Legitimate Requests Blocked

**Solution**:
1. Increase anomaly threshold
2. Disable specific rule for path
3. Add to allowlist

### Too Many Attacks Pass Through

**Solution**:
1. Lower anomaly threshold
2. Add custom rules
3. Increase rule scores

### High Latency

**Solution**:
1. Reduce number of rules
2. Optimize regex patterns
3. Skip inspection for some paths

### CPU High

**Solution**:
1. Simplify rule patterns
2. Disable unused rules
3. Skip static assets

## References

- [OWASP CRS Documentation](https://github.com/coreruleset/coreruleset/wiki)
- [ModSecurity Manual](https://github.com/SpiderLabs/ModSecurity/wiki)
- [Regex Performance](https://www.regular-expressions.info/performance.html)
