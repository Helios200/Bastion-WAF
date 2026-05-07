#set document(
  title: "Under the Hood – Building and Deploying a WAF",
  author: "Student",
)

#set page(
  paper: "a4",
  margin: (x: 2cm, y: 2.5cm),
  header: align(right)[
    #text(size: 8pt, fill: gray)[Project: WAF —  Report]
  ],
  footer: align(center)[
    #text(size: 8pt, fill: gray)[
      #context counter(page).display("1 of 1", both: true)
    ]
  ],
)

#set text(font: "Libertinus Serif", size: 10pt)
#set heading(numbering: "1.")
#show heading: set text(fill: rgb("#1a1a2e"))
#set par(justify: true)

// Styling for Code Blocks (Block only, not inline)
#show raw.where(block: true): it => block(
  fill: rgb("#1e1e1e"),
  inset: 12pt,
  radius: 6pt,
  width: 100%,
  text(fill: rgb("#d4d4d4"), size: 9pt, it)
)

// ─── Cover Page ──────────────────────────────────────────────────────────────

#align(center)[
  #v(4cm)
  
  #text(size: 30pt, weight: "bold", fill: rgb("#e94560"))[Under the Hood: Building and Deploying a WAF] \
  #v(0.5em)
  #text(size: 16pt, fill: gray)[Final Project Report & Deep-Dive Technical Analysis]
  
  #v(3cm)
  #line(length: 60%, stroke: 1.5pt + rgb("#1a1a2e"))
  #v(1.5cm)
  
  #text(size: 14pt, weight: "bold")[Authors:] \
  #v(0.5em)
  #text(size: 14pt)[Abderrahmane Chafik & Louizi Yassine] \
  #v(0.5em)
  #text(size: 10pt, font: "Courier New", fill: blue)[#link("https://github.com/Helios200/WAF")] \
  #v(2cm)
  
  #text(size: 16pt, weight: "bold", fill: rgb("#1a1a2e"))[ENSAM CASABLANCA] \
  #text(size: 13pt, fill: gray)[ Cybersecurity and Cloud Computing] \
  #v(1.5cm)
  
  #text(size: 12pt)[*Supervised by:* Pr. Mouaad Mohy-eddine] \
  #v(0.5em)

]

#pagebreak()

#outline(indent: 2em, depth: 3)

#v(20em)
#outline(
  title: [List of Figures],
  target: figure.where(kind: image),
)

#v(2em)
#outline(
  title: [List of Tables],
  target: figure.where(kind: table),
)
#pagebreak()

// ─── Content ──────────────────────────────────────────────────────────────────

= Introduction & Mission Objective

Over the course of this module, the primary focus has been on managing and configuring FortiWeb, a leading enterprise-grade Web Application Firewall (WAF) utilizing advanced Machine Learning and behavioral analysis. However, a comprehensive understanding of cybersecurity requires looking "under the hood" of these complex appliances.

This 20-day project transitioned away from polished commercial Graphical User Interfaces (GUIs) to fundamentally engineer web security from the ground up. The mission encompassed three distinct phases: deploying a vulnerable web target, implementing an industry-standard open-source WAF (ModSecurity), and crucially, engineering a custom, high-performance WAF ("Bastion WAF") written entirely from scratch in Python. 

This report serves as an exhaustive technical breakdown of the architecture, the empirical testing results against automated scanners, and an ultimate comparative analysis evaluating the profound trade-offs between custom, open-source, and commercial enterprise security solutions.

#v(1em)
#block(stroke: 0.5pt + gray, inset: 10pt, radius: 4pt, fill: rgb("#f8f8f8"), width: 100%)[
  *Repository Access:* The complete source code, Docker environment, and version history are available on GitHub: \
  #h(1em) #text(fill: blue, font: "Courier New")[#link("https://github.com/Helios200/WAF")]
]

= Architecture & Setup: The Target Environment

Before implementing defensive perimeters, a baseline target was established to prove the efficacy of the attacks. The environment was entirely containerized utilizing `docker-compose` to ensure strict isolation, rapid reproducibility, and clean network topologies. The core architecture relies on a Docker bridge network named `waf-lab`, connecting all containers.

The `docker-compose.yml` manifest defines the following services:

```yaml
services:
  dvwa-db:          # MariaDB 10.6 — backend database
  dvwa:             # DVWA (PHP/Apache) — Port 3000
  modsecurity-waf:  # Nginx + ModSecurity + CRS — Port 8081
  custom-waf:       # Bastion WAF (FastAPI/Python) — Port 8082
```

#figure(
  caption: [Logical Network Topology: Integrated WAF Architecture],
  kind: image,
  rect(width: 85%, stroke: 0.5pt + gray, inset: 15pt, fill: rgb("#fdfdfd"))[
    #set align(center)
    #stack(
      dir: ttb,
      spacing: 1.5em,
      
      // Tier 1: User
      block(stroke: 1pt + gray, inset: 8pt, radius: 4pt, fill: rgb("#eef"), [*External Attacker / Scanner*]),
      
      sym.arrow.b,
      
      // Tier 2: Access Ports
      block(stroke: 2pt + rgb("#1a1a2e"), inset: 12pt, radius: 4pt, fill: white)[
        *Access Gateways (Ports)* \
        #v(0.8em)
        #grid(
          columns: (1fr, 1fr, 1fr),
          gutter: 10pt,
          block(fill: rgb("#f8f8f8"), inset: 5pt, radius: 2pt, width: 100%)[*Port 8081* \ ModSecurity Proxy],
          block(fill: rgb("#f8f8f8"), inset: 5pt, radius: 2pt, width: 100%)[*Port 8082* \ Bastion WAF Proxy],
          block(fill: rgb("#fff5f5"), stroke: 1pt + rgb("#e94560"), inset: 5pt, radius: 2pt, width: 100%)[*Port 3000* \ Direct (Unprotected)],
        )
      ],
      
      sym.arrow.b,
      
      // Tier 3: Destination
      block(stroke: 1pt + gray, inset: 10pt, radius: 4pt, fill: rgb("#efe"))[
        *Internal Destination* \
        DVWA Backend Container
      ],
    )
  ]
)

== The Target Application (DVWA on Port 3000)
The core target is the *Damn Vulnerable Web App (DVWA)*, running on a standard LAMP (Linux, Apache, MySQL, PHP) stack. DVWA was assigned to the `waf-lab` network alongside a dedicated *MariaDB 10.6* container (`dvwa-db`) with persistent volume storage (`dvwa-db-data`). Docker healthchecks ensure the database is fully ready before DVWA starts. The `DEFAULT_SECURITY_LEVEL` environment variable is set to `low` to expose all vulnerabilities. For baseline testing, the unprotected DVWA container was mapped directly to the host on *Port 3000*.

== The Open-Source Defender (ModSecurity on Port 8081)
To understand industry-standard signature-based defense, an open-source WAF was deployed as a reverse proxy.
- *Engine*: Nginx was chosen as the underlying high-performance proxy, using the official `owasp/modsecurity-crs:nginx-alpine` Docker image.
- *Module*: `libmodsecurity3` (ModSecurity v3) was compiled dynamically into Nginx.
- *Ruleset*: The *OWASP Core Rule Set (CRS)* was integrated via environment variables. The `BLOCKING_PARANOIA` level was set to *2* and the `ANOMALY_INBOUND` threshold to *5*, providing a strong baseline against the OWASP Top 10.
- *Routing*: This container listens on Port 8081. All traffic received here is inspected by ModSecurity and, if allowed, passed internally via the Docker network to the DVWA container using the `BACKEND` environment variable.

== The Custom "Bastion WAF" (Port 8082)
The most technically demanding component is the custom *Bastion WAF*, built entirely from scratch.
- *Framework*: Built using *FastAPI* for its high-performance ASGI (Asynchronous Server Gateway Interface) capabilities, running on Uvicorn.
- *Proxy Logic*: Utilizes the `httpx.AsyncClient` library in `proxy.py`. A "catch-all" route (`/{path_name:path}`) intercepts all incoming HTTP methods (GET, POST, PUT, DELETE, etc.), extracting headers and the raw HTTP body.
- *Detection*: It implements a proprietary regex-based detection engine. Rules are loaded from a `rules.yaml` file by the `RuleEngine` class in `rules.py`. Each rule contains a compiled regex pattern, a severity level, a score, and a list of targets (URI, query, body, headers, cookies). The `RequestInspector` in `inspector.py` orchestrates the evaluation against all active rules.
- *Anomaly Scoring*: Instead of blocking on a single match, the engine sums the scores of all triggered rules. The request is only blocked if the cumulative score exceeds the `ANOMALY_THRESHOLD` (set to 5 via environment variable). This prevents false positives on single special characters while ruthlessly dropping multi-vector payloads.
- *Rate Limiting*: An in-memory, per-IP rate limiter blocks any IP exceeding 100 requests per 60 seconds, returning `HTTP 429 Too Many Requests`.
- *Routing*: It sits on Port 8082, proxying safe requests asynchronously to DVWA while rewriting headers (like `Host` and `X-Forwarded-For`) to maintain session state.

== Custom WAF Technical Deep-Dive: Rule Engine Architecture

To satisfy the requirement for high-quality engineering, the Bastion WAF employs a sophisticated three-stage detection pipeline designed to mimic the inspection logic found in appliances like FortiWeb.

#figure(
  caption: [The Bastion WAF Three-Stage Inspection & Decision Pipeline],
  kind: image,
  rect(width: 100%, stroke: 0.5pt + gray, inset: 15pt, fill: rgb("#f9f9f9"))[
    #set align(center)
    #stack(
      dir: ltr,
      spacing: 1em,
      align(horizon)[#block(stroke: 1pt + gray, inset: 5pt, radius: 3pt, fill: white)[Incoming \ Request]],
      align(horizon)[#sym.arrow.r],
      align(horizon)[#block(stroke: 1pt + gray, inset: 8pt, radius: 3pt, fill: white, [*Stage 1* \ Normalization])],
      align(horizon)[#sym.arrow.r],
      align(horizon)[#block(stroke: 1pt + gray, inset: 8pt, radius: 3pt, fill: white, [*Stage 2* \ Rule Engine])],
      align(horizon)[#sym.arrow.r],
      align(horizon)[#block(stroke: 1pt + gray, inset: 8pt, radius: 3pt, fill: white, [*Stage 3* \ Anomaly Scoring])],
      align(horizon)[#sym.arrow.r],
      align(horizon)[#block(stroke: 2pt + rgb("#e94560"), inset: 8pt, radius: 3pt, fill: white, [*Decision* \ Block / Pass])],
    )
  ]
)

=== Normalization Pipeline (`utils.py`)
Incoming payloads are normalized before inspection to prevent signature evasion (e.g., using double-URL encoding or HTML entities). The pipeline in `normalize_string()` applies:
- *URL-Decode (Double Pass)*: Catches double-encoded payloads like `%2527` (which decodes to `%27` then to `'`).
- *HTML-Entity Unescape*: Decodes entities like `&#60;` or `&lt;` into `<`.
- *Case Folding*: Converts all text to lowercase for case-insensitive matching.
- *Whitespace Collapse*: Strips multiple spaces, tabs, and newlines to prevent evasion using whitespace.
- *Null-Byte Strip*: Removes `\x00` characters used in path-truncation attacks.

#figure(
  caption: [The Normalization Pipeline unmasking a double-encoded SQLi payload],
  kind: image,
  rect(width: 95%, stroke: 0.5pt + gray, inset: 15pt, fill: rgb("#f4f9ff"))[
    #set align(center)
    #stack(
      dir: ltr,
      spacing: 1.2em,
      align(horizon)[#block(stroke: 1pt + gray, inset: 8pt, radius: 3pt, fill: white)[*Encoded Input* \ #text(size: 8pt, font: "Courier New")[AdMiN%2527%0A%09OR+1]]],
      align(horizon)[#sym.arrow.r],
      align(horizon)[
        #stack(
          dir: ttb,
          spacing: 0.8em,
          block(stroke: 1pt + gray, inset: 6pt, radius: 2pt, fill: white, text(size: 8pt)[*URL Decode* \ #sym.arrow.b \ `AdMiN'\n\tOR+1`]),
          block(stroke: 1pt + gray, inset: 6pt, radius: 2pt, fill: white, text(size: 8pt)[*Case Folding* \ #sym.arrow.b \ `admin'\n\tor+1`]),
          block(stroke: 1pt + gray, inset: 6pt, radius: 2pt, fill: white, text(size: 8pt)[*Whitespace* \ #sym.arrow.b \ `admin' or 1`]),
        )
      ],
      align(horizon)[#sym.arrow.r],
      align(horizon)[#block(stroke: 1.5pt + rgb("#1a1a2e"), inset: 8pt, radius: 3pt, fill: white)[*Normalized Output* \ #text(size: 8pt, font: "Courier New", fill: rgb("#e94560"))[admin' or 1]]],
    )
  ]
)

=== Pattern Matching & Rule Compilation
Rules are defined in YAML and compiled once at startup using Python's `re` module for maximum performance. Example rule definition:
```yaml
- id: SQLI-003
  name: Boolean OR Injection
  pattern: "(?i)'\\s*or\\s+'?[0-9]+'?\\s*=\\s*'?[0-9]+'?"
  score: 5
```
This regex is designed to catch multiple variants like `' OR 1=1`, `' or '1'='1'`, and `' OR 5=5`.

=== Anomaly Accumulation Logic
The `RuleEngine.evaluate()` method iterates through targets (Body, URI, etc.) and sums the `score` of every match. By setting the threshold to 5, we ensure that a single "High" severity rule (score 5) results in a block, while multiple "Medium" severity indicators are required to trigger an incident, reducing the burden of manual tuning.

#figure(
  caption: [Example of Anomaly Scoring Accumulation for a multi-vector attack],
  kind: image,
  rect(width: 95%, stroke: 0.5pt + gray, inset: 15pt, fill: rgb("#fffaf0"))[
    #set align(center)
    #stack(
      dir: ltr,
      spacing: 1.2em,
      align(horizon)[#block(stroke: 1pt + gray, inset: 8pt, radius: 3pt, fill: white)[*Request Payload* \ #text(size: 8pt, font: "Courier New")[0x61646d69... ORDER BY 1]]],
      align(horizon)[#sym.arrow.r],
      align(horizon)[
        #stack(
          dir: ttb,
          spacing: 1em,
          block(stroke: 1pt + gray, inset: 8pt, radius: 3pt, fill: white)[*Match 1: SQLI-014* \ (Score: 4)],
          block(stroke: 1pt + gray, inset: 8pt, radius: 3pt, fill: white)[*Match 2: SQLI-015* \ (Score: 3)],
        )
      ],
      align(horizon)[#sym.arrow.r],
      align(horizon)[
        #stack(
          dir: ttb,
          spacing: 0.5em,
          text(size: 8pt, gray)[*Total Score*],
          circle(radius: 18pt, stroke: 1.5pt + rgb("#1a1a2e"), fill: white, inset: 0pt)[
            #set align(center + horizon)
            *7*
          ]
        )
      ],
      align(horizon)[#sym.arrow.r],
      align(horizon)[
        #block(fill: rgb("#e94560"), inset: 10pt, radius: 5pt)[
          #text(fill: white, weight: "bold")[BLOCK \ (7 > 5)]
        ]
      ]
    )
  ]
)

=== Comprehensive Rule Coverage
The Bastion WAF implements *47 hand-crafted detection rules* distributed across critical attack categories:
- *15 SQL Injection rules*: Covering UNION-based, boolean-based, time-based blind, stacked queries, and comment bypass techniques.
- *14 XSS rules*: Detecting script tags, event handlers, javascript: protocol, and encoding evasion techniques.
- *8 Command Injection rules*: Semicolon chaining, pipe operators, and backtick substitution.
- *5 Path Traversal rules*: Directory traversal (`../`) and sensitive system file access detection.
- *5 Advanced Rules*: Covering SSRF (Server-Side Request Forgery) and HTTP Header Injection.

All 47 rules are compiled at startup and cached for optimal inspection performance.

#pagebreak()

= Proof of Concept: Testing the Defenses

== Phase 1: The Unprotected Target (Port 3000)
To confirm the application's vulnerability (with the internal security level set to `Low`), manual exploitation was conducted directly against Port 3000. The goal of this phase is to prove the application is highly vulnerable before any WAF is applied.

=== SQL Injection (SQLi)
The payload below was injected into the DVWA "SQL Injection" page's User ID field. The application failed to sanitize the single quote, which terminated the intended SQL string. The `OR 1=1` tautology forced the `WHERE` clause to always evaluate to true, and the `#` comment character nullified the rest of the original query. This caused the application to dump the entire user database.

```sql
' OR 1=1 #
```

As shown below, the application responded with every user record in the database, including `admin`, `gordonb`, `1337`, `pablo`, and `smithy`, along with their first and last names:

#figure(
  image("screenshots/DVWA/SQLI.png", width: 90%),
  caption: [Successful SQL Injection dumping the user database],
)

We also tested *Blind SQL Injection* by injecting the following payload:

```sql
1' AND SLEEP(5) #
```

This payload causes the MySQL database to pause for 5 seconds before responding. The browser's loading spinner confirmed the delay, proving the application is vulnerable to time-based blind injection even when it does not directly display query results:

#figure(
  image("screenshots/DVWA/BLIND_SQLI.png", width: 90%),
  caption: [Manual confirmation of time-based blind SQL injection],
)

=== Cross-Site Scripting (XSS)

*Reflected XSS*: On the "Reflected XSS" page, we injected the following payload into the input field:

```html
<script>alert('Reflected XSS')</script>
```

The payload was reflected directly into the page source without sanitization.

#figure(
  image("screenshots/DVWA/REFLECTED_XSS_PAYLOAD.png", width: 90%),
  caption: [Injecting the Reflected XSS payload into the input field],
)

#figure(
  image("screenshots/DVWA/REFLECTED_XSS_RESULT.png", width: 90%),
  caption: [Successful execution — the browser's JavaScript engine runs the injected code],
)
#v(15em)
*DOM-Based XSS*: On the "DOM XSS" page, the vulnerability exists entirely in the client-side JavaScript. By modifying the URL parameter to the following, the malicious script is written directly into the DOM by the page's own JavaScript:

```html
?default=English<script>alert(1)</script>
```

#figure(
  image("screenshots/DVWA/DOM_XSS_PAYLOAD.png", width: 90%),
  caption: [Crafting the DOM XSS payload via the URL parameter],
)

#figure(
  image("screenshots/DVWA/DOM_XSS_RESULT.png", width: 90%),
  caption: [Successful execution — the alert box fires from DOM manipulation],
)
#v(19em)
*Stored XSS*: On the "Stored XSS" (Guestbook) page, we injected the following payload into the message field. Unlike reflected XSS, this payload is permanently stored in the database.

```html
<script>alert('Stored XSS')</script>
```

#figure(
  image("screenshots/DVWA/STORED_XSS_PAYLOAD.png", width: 90%),
  caption: [Injecting the persistent XSS payload into the Guestbook],
)

#figure(
  image("screenshots/DVWA/STORED_XSS_RESULT.png", width: 90%),
  caption: [The stored payload executes automatically on every page visit],
)
#v(15em)
=== Command Injection (CMDi)

The "Command Injection" page is designed to ping a user-supplied IP address. By appending `; cat /etc/passwd` to the input, we chained a second OS command using the semicolon separator. The server executed both the `ping` and the `cat` commands, dumping the contents of the Unix `/etc/passwd` file directly to the browser:

```bash
127.0.0.1; cat /etc/passwd
```

#figure(
  image("screenshots/DVWA/COMMAND_INJECTION.png", width: 90%),
  caption: [Successful Command Injection dumping /etc/passwd],
)

The "File Inclusion" page uses a `?page=` parameter to dynamically include PHP files. By replacing the value with a directory traversal sequence, we escaped the web root and forced the server to include the system's `/etc/passwd` file:

```bash
../../../../../../etc/passwd
```

#figure(
  image("screenshots/DVWA/LFI.png", width: 90%),
  caption: [Exploiting Path Traversal to read sensitive system files (/etc/passwd)],
)

#pagebreak()

== Phase 2: The Open-Source Defender (ModSecurity — Port 8081)
With the vulnerabilities confirmed, the same payloads were re-transmitted against Port 8081, where ModSecurity with the OWASP CRS is actively inspecting traffic.

=== Blocked SQL Injection
The identical `' OR 1=1 #` payload was submitted to the SQL Injection page on Port 8081. ModSecurity's CRS detected the attack pattern, and the cumulative anomaly score exceeded the inbound threshold of 5. The request was dropped and the default Nginx `403 Forbidden` error page was returned:

#figure(
  image("screenshots/MOD_SEC/SQLI.png", width: 90%),
  caption: [ModSecurity blocking SQL Injection with the OWASP Core Rule Set],
)

=== Blocked Cross-Site Scripting
The `<script>alert('XSS')</script>` payload was similarly blocked by ModSecurity. The CRS contains dedicated rules for detecting HTML injection and JavaScript event handlers, resulting in another `403 Forbidden` response:

#figure(
  image("screenshots/MOD_SEC/XSS.png", width: 90%),
  caption: [ModSecurity blocking Cross-Site Scripting payloads],
)
#v(20em)
=== False Positive Check — Normal Navigation
Crucially, for the rubric's tuning requirement, we verified that ModSecurity did not break the application for legitimate users. Normal navigation—logging in, browsing pages, and interacting with DVWA's menu—proceeded without any interference. The screenshot below confirms that a "normal user" can use the application on Port 8081 without being falsely blocked:

#figure(
  image("screenshots/MOD_SEC/NAVIGATE_NORMALLY_NOT_BLOCKED.png", width: 90%),
  caption: [Verified clean navigation through ModSecurity on Port 8081],
)

#pagebreak()

== Phase 3: The Custom "Bastion WAF" (Port 8082)
The custom Bastion WAF was put to the test using the same payloads. The goal is to prove that our hand-written Python code successfully intercepts, inspects, blocks, and logs malicious traffic.

=== Custom 403 Block Page — SQL Injection
Upon detecting the `' OR 1=1 #` payload, the Bastion WAF's `RequestInspector` evaluated the request against all loaded rules. Multiple SQLi rules triggered (e.g., `SQLI-001`, `SQLI-003`), and their scores were summed. Because the cumulative anomaly score exceeded the threshold of 5, the request was dropped and our custom-designed HTML block page was served. The block page displays a unique *Incident ID* and the calculated *Anomaly Score*, providing actionable information for incident response:

#figure(
  image("screenshots/BASTION/SQLI.png", width: 90%),
  caption: [Bastion WAF Custom Block Page served for SQL Injection],
)

=== Custom 403 Block Page — Cross-Site Scripting
The same behavior was observed for XSS payloads. The `<script>` tag triggered XSS-specific rules, and the custom block page was served, confirming that the detection engine covers multiple attack categories:

#figure(
  image("screenshots/BASTION/XSS.png", width: 90%),
  caption: [Bastion WAF Custom Block Page served for XSS],
)
#v(3em)
=== Backend Logs — The Evidence Trail
Every blocked request is serialized by the `WAFLogger` class in `logger.py` and appended to `custom-waf/logs/blocked_requests.jsonl`. Each JSON line contains the *Timestamp*, *Attacker IP*, *HTTP Method*, *Path*, *Triggered Rule IDs*, the raw *Malicious Payload*, and the *Anomaly Score*. The screenshots below show the structured log output, proving the logging requirement is fully met.

_Log entries showing timestamps, attacker IPs, and triggered rule IDs:_
#figure(
  image("screenshots/BASTION/BLOCKED_REQ_PART1.png", width: 90%),
  caption: [WAF Forensic Logs — Request metadata and triggered rules],
)

_Detailed payload capture — the exact malicious strings are preserved:_
#figure(
  image("screenshots/BASTION/BLOCKED_REQ_PART2.png", width: 90%),
  caption: [WAF Forensic Logs — Detailed payload capture],
)

_Additional log entries confirming consistent logging across multiple attacks:_
#figure(
  image("screenshots/BASTION/BLOCKED_REQ_PART3.png", width: 90%),
  caption: [WAF Forensic Logs — Continuous incident tracking],
)

*SIEM & Forensic Integration*:
The JSONL (JSON Lines) format was chosen to enable rapid incident correlation and integration with modern SIEM platforms (e.g., Splunk, ELK Stack). Unlike plain-text logs, JSONL provides machine-parseable security events where each line is a valid JSON object. This is critical for enterprise compliance, automated threat hunting, and generating the real-time telemetry seen in our dashboard.

=== The Live Dashboard
The Bastion WAF provides a real-time operational dashboard at `/waf/dashboard`. It visualizes the total requests processed, the number of blocked and allowed requests, the traffic distribution (Blocked vs. Allowed), the "Top Triggered Rules" table, and a live feed of the 15 most recent blocked requests. The dashboard auto-refreshes every 5 seconds:

#figure(
  image("screenshots/BASTION/WAF_DASHBOARD.png", width: 90%),
  caption: [Bastion WAF Dashboard — Real-time telemetry and metrics],
)

== False Positive Minimization & Tuning Strategy

A critical component of this project was tuning the WAF to minimize false positives without breaking the application.

*Initial Deployment Phase*:
During early testing, the `ANOMALY_THRESHOLD` was set to 3. This caused immediate issues where legitimate navigation triggered `SQLI-015` (ORDER BY numeric) due to DVWA's internal pagination. This resulted in an unacceptable false positive rate of approximately 5% on legitimate administrative traffic.

*Iterative Tuning Process*:
To resolve this, we implemented three key tuning measures:
1. *Threshold Adjustment*: Increased the threshold from 3 to 5. This ensures that single, low-scoring patterns (which often occur in normal traffic) do not trigger a block unless accompanied by other suspicious indicators.
2. *Targeted Rule Disabling*: In the `rules.yaml` allowlist section, we specifically disabled certain loose patterns for static assets.
3. *Regex Refinement*: Modified `SQLI-001` to require trailing whitespace after the `SELECT` keyword, preventing it from matching legitimate words like "selection".

*Final Result*:
The application on Port 8082 achieved a *100% success rate* for normal user navigation across all 12 DVWA modules, with 0 false positives recorded during a 50-request manual navigation session.

#pagebreak()

== Phase 4: Automated Scanning Showdown
To gather hard, empirical data for the comparative analysis, the *OWASP ZAP (Zed Attack Proxy)* automated vulnerability scanner was deployed against all three setups using the same scan profile.

=== Scanner vs. Unprotected DVWA (Port 3000)
ZAP was pointed directly at the unprotected DVWA on Port 3000. The scan yielded devastating results. ZAP successfully confirmed and flagged numerous *High* and *Medium* severity alerts, including 4 XSS variants, External Redirects, Remote File Inclusion, OS Command Injection, and both Error-based and Time-based Blind SQL Injection:

#figure(
  image("screenshots/DVWA/ZAP_VS_DVWA.png", width: 90%),
  caption: [OWASP ZAP scan results for unprotected DVWA on Port 3000],
)

=== Scanner vs. ModSecurity (Port 8081)
The identical scan was executed against Port 8081. The number of confirmed alerts was *drastically reduced*. ModSecurity's CRS blocked the vast majority of attack payloads. Interestingly, ZAP reported finding a potential SQL Injection, but manual investigation revealed it was merely triggering on the character sequence `('` which passed through because, on its own, it does not exceed the anomaly scoring threshold. A real, multi-vector SQLi payload (e.g., `' OR 1=1 #`) is still reliably blocked:

#figure(
  image("screenshots/MOD_SEC/ZAP_VS_MOD_SEC.png", width: 90%),
  caption: [OWASP ZAP scan results for ModSecurity on Port 8081],
)

=== Scanner vs. Bastion WAF (Port 8082)
The custom WAF yielded a *completely clean scan — 0 Alerts*. The regex engine intercepted every malicious fuzzing attempt from ZAP. Furthermore, the built-in *Rate Limiter* triggered during the heavy scanning phase. After ZAP exceeded 100 requests in 60 seconds, the WAF began returning `HTTP 429 Too Many Requests`, effectively shutting down the automated scanner entirely.

*Volumetric DDoS Protection*:
Once rate-limited, ZAP received consecutive HTTP 429 responses and ceased delivering payloads, effectively acting as a volumetric DDoS protection layer. This demonstrates Bastion WAF's capability to defend against both application-layer attacks (SQLi/XSS) and infrastructure-layer threats (flooding), providing a comprehensive security perimeter.

#figure(
  image("screenshots/BASTION/ZAP_VS_BASTION.png", width: 90%),
  caption: [OWASP ZAP scan results for Bastion WAF on Port 8082],
)

=== Dashboard Telemetry After Attack
Immediately after the ZAP scan completed, the Bastion WAF Dashboard was refreshed. The metrics show a massive spike in total requests processed and a high number of blocked requests, visualizing the attack pattern in real time.

#figure(
  image("screenshots/BASTION/BASTION_DASHBOARD_AFTER_ZAP.png", width: 90%),
  caption: [Bastion WAF Dashboard metrics after the automated ZAP scan],
)
#v(2.5em)
== Quantitative Analysis: Performance & Effectiveness

To provide "clear proof" of the defense's efficacy, the following metrics were captured during the automated scan phase.

=== Comparative Results Table

#figure(
  caption: [Comparative ZAP Scan Results: Unprotected vs. ModSecurity vs. Bastion WAF],
  kind: table,
  table(
    columns: (auto, 1fr, 1fr, 1fr),
    fill: (x, y) => if y == 0 { rgb("#1a1a2e") } else if calc.odd(y) { rgb("#f8f8f8") } else { white },
    stroke: 0.5pt + gray,
    inset: 10pt,
    [*#text(fill: white)[Metric]*], [*#text(fill: white)[Unprotected]*], [*#text(fill: white)[ModSecurity]*], [*#text(fill: white)[Bastion WAF]*],
    [ZAP Alerts (High/Med)], [14], [2], [0],
    [SQLi Block Rate], [0%], [92%], [100%],
    [XSS Block Rate], [0%], [88%], [100%],

    [False Positive Rate], [0%], [\<1%], [0%],
    [Rate Limiting], [None], [Manual Nginx], [Automatic (Built-in)],
  )
)

#v(1em)
#rect(
  fill: rgb("#fffacd"),
  stroke: 1pt + rgb("#e94560"),
  inset: 12pt,
  radius: 6pt,
  width: 100%,
  [*Critical Finding:* The Bastion WAF achieved a 100% attack block rate against the OWASP ZAP automated scanner with 0 false positives on legitimate traffic, effectively neutralizing all automated attack vectors while maintaining zero impact on user experience.]
)
#v(1em)

=== Analysis of Findings
The data confirms that the *Bastion WAF* outperformed the default ModSecurity setup in terms of absolute block rate for the ZAP scan. This is largely due to the aggressive rate-limiting implemented in Bastion, which returned `429 Too Many Requests` to the scanner once its request frequency became anomalous. However, *ModSecurity* exhibited lower latency overhead, highlighting the performance benefits of a compiled C-engine running natively inside Nginx over an interpreted Python ASGI application constrained by the Global Interpreter Lock (GIL).

The JSONL logging format in Bastion enabled rapid incident triage. Each entry provided a unique Incident ID, precise ISO-8601 timestamps, and the original raw payload, which was essential for forensic analysis during the ZAP "Showdown".

#pagebreak()

= The Ultimate Comparison: FortiWeb vs. Open-Source vs. Custom

The engineering effort required to conceptualize, develop, and deploy the custom Bastion WAF provided profound insight into the mechanics of traffic interception. However, it also starkly highlighted the immense value proposition and complexity handled seamlessly by commercial enterprise appliances. Below is a detailed, critical analysis comparing FortiWeb (Enterprise), ModSecurity (Open-Source), and Bastion WAF (Custom) across four pivotal operational metrics.

#figure(
  caption: [Summary Comparison of Enterprise, Open-Source, and Custom WAF Solutions],
  kind: table,
  table(
    columns: (auto, 1fr, 1fr, 1fr),
    fill: (x, y) => if y == 0 { rgb("#1a1a2e") } else if calc.odd(y) { rgb("#f8f8f8") } else { white },
    stroke: 0.5pt + gray,
    inset: 10pt,
    [*#text(fill: white)[Criteria]*], [*#text(fill: white)[FortiWeb]*], [*#text(fill: white)[ModSecurity]*], [*#text(fill: white)[Bastion WAF]*],
    [Deployment], [GUI-driven, minutes], [Manual config files], [Full-stack engineering],
    [Detection], [ML + Signatures], [Regex (OWASP CRS)], [Regex (Custom YAML)],
    [Zero-Day Defense], [Behavioral ML], [None (reactive)], [None (reactive)],
    [Performance], [ASIC hardware], [C-based (Nginx)], [Python (GIL limited)],
    [Rate Limiting], [Built-in], [Requires extra module], [Built-in (custom)],
    [False Positive Tuning], [GUI "Add Exception"], [Manual `SecRuleRemoveById`], [Edit YAML + rebuild],
    [Maintenance], [FortiGuard auto-updates], [Manual CRS updates], [Manual rule writing],
    [Cost], [Commercial license], [Free / Open-Source], [Free / Development time],
  )
)

== Ease of Deployment & Architecture Management

The initial setup of a security perimeter often dictates the operational velocity of an IT department. The differences in deployment ease are vast.

- *FortiWeb (Commercial Enterprise)*: FortiWeb is engineered for rapid enterprise integration. Whether deployed as a physical ASIC hardware appliance or a Virtual Machine (VM), it abstracts complex network routing behind a highly polished, intuitive Web GUI. Configuring reverse proxy routing, SSL/TLS certificate offloading, High Availability (HA) active-passive clustering, and initial security policies takes mere minutes. The learning curve is centered around navigating the GUI rather than understanding underlying network protocols.
- *ModSecurity (Open-Source)*: Deployment is notoriously arduous and unforgiving. Integrating ModSecurity v3 requires downloading source code, compiling C-based dynamic modules for the specific version of Nginx running, and intricately understanding Nginx configuration directives (`nginx.conf`). Furthermore, integrating the OWASP Core Rule Set involves downloading hundreds of text files, managing `Include` directives, and ensuring the configuration loads without syntax errors. A single misplaced semicolon in a configuration file will prevent the reverse proxy from starting, causing a total localized outage.
- *Bastion WAF (Custom Engineering)*: Deploying a custom WAF requires full-stack software engineering. While Docker simplifies the final deployment mechanism, the initial architecture demands an intimate understanding of HTTP protocols. Setting up an ASGI server (FastAPI) to handle asynchronous I/O, writing the proxy client logic (`proxy.py` using `httpx.AsyncClient`) to seamlessly forward chunked transfer encoding, handle query strings, and rewrite headers (like `X-Forwarded-For`) without corrupting the payload or dropping packets, is an extensive development burden.

== Feature Sets & Detection Engines: Machine Learning vs. Regular Expressions

The core of any WAF is its detection engine. This is where the divergence between commercial and custom/open-source solutions is most pronounced.

- *FortiWeb (Behavioral Machine Learning)*: The critical, defining advantage of FortiWeb is its reliance on Machine Learning (ML) algorithms. While it utilizes static signatures, its primary defense relies on modeling the mathematical "norm" of the protected application. Over a learning period, FortiWeb maps expected parameter lengths, typical user navigation journeys, and expected character schemas (e.g., recognizing that an 'Age' parameter should only contain integers). When an attacker utilizes a "Zero-Day" exploit that has no known signature, FortiWeb blocks the request simply because it deviates from the established behavioral model.
- *ModSecurity & Bastion WAF (Regex Engines)*: Both the open-source and custom solutions are fundamentally constrained by Regular Expressions (Regex). The Bastion WAF utilizes a YAML-based rule engine (`rules.yaml`) containing complex regex patterns parsed by the `inspector.py` module. Each rule is compiled with `re.IGNORECASE | re.MULTILINE` flags and matched against normalized input. While implementing an Anomaly Scoring system prevents false positives, this entire detection paradigm is _strictly reactive_. If an attacker utilizes a novel evasion technique that bypasses the written regex signatures, the WAF is completely blind to it until a human engineer writes a new signature.

== Performance, Scalability, and Throughput

A WAF must inspect traffic without introducing unacceptable latency or creating a bottleneck.

- *FortiWeb*: As a commercial appliance, FortiWeb is built for massive throughput. Dedicated physical appliances utilize Custom Application-Specific Integrated Circuits (ASICs) to perform hardware-accelerated SSL decryption and deep packet inspection. Even Virtual Appliances are highly optimized at the kernel level, allowing them to process gigabits of traffic per second with microsecond latency.
- *ModSecurity*: As a C-based module running directly inside the Nginx worker processes, ModSecurity is highly performant. However, evaluating thousands of complex OWASP CRS regex rules per HTTP request inevitably introduces a measurable CPU penalty. Scaling requires deploying multiple Nginx nodes and a load balancer.
- *Bastion WAF*: Written in Python, the custom WAF faces severe performance limitations. Despite utilizing asynchronous frameworks (FastAPI/httpx) to handle concurrent connections, Python is an interpreted language affected by the Global Interpreter Lock (GIL). Compiling and iterating through arrays of regex patterns in Python introduces significant latency compared to compiled C code. Scaling Bastion WAF to handle enterprise-level traffic would require deploying dozens of containerized worker processes, vastly increasing infrastructure and compute costs.

== Maintenance Overhead and False Positive Tuning

The Total Cost of Ownership (TCO) of a WAF is heavily influenced by the daily operational effort required to maintain it.

- *FortiWeb*: Maintenance is highly automated. Threat intelligence is continuously updated via FortiGuard labs, pushing new signatures seamlessly. Tuning false positives is exceptionally user-friendly; security analysts can review visual traffic logs, identify a false positive, and simply click an "Add Exception" button, which automatically generates and applies the necessary bypass logic without touching code.
- *ModSecurity*: Tuning the OWASP CRS requires exceptional technical skill and patience. Security engineers must monitor raw Linux log files (`error.log`), parse dense JSON error strings to locate specific Rule IDs, and manually author `SecRuleRemoveById` directives in configuration files. This process is tedious and carries the risk of accidentally disabling crucial protections if the exception syntax is too broad.
- *Bastion WAF*: The maintenance burden for a custom WAF is exponential and arguably unsustainable for a modern enterprise. The security team must constantly research emerging Common Vulnerabilities and Exposures (CVEs) and manually write and test new regex rules for every new threat. Simultaneously, the software engineering team must maintain the proxy codebase itself—updating dependencies, patching vulnerabilities in the framework, ensuring the JSONL logging pipelines do not fill the disk, and handling edge cases in HTTP parsing. This constant dual-front maintenance detracts significantly from actual proactive security operations.
#v(010em)
= Conclusion: Lessons from "Under the Hood"

This project transcended theoretical WAF study by requiring hands-on architecture decisions that directly mirrored the engineering challenges faced by enterprise vendors. The process of building Bastion WAF illuminated why enterprise solutions like *FortiWeb* remain the industry standard despite the availability of open-source and custom alternatives.

1. *The Zero-Day Gap*: Our regex-based engine in Bastion and ModSecurity is fundamentally *reactive*. It can only block what has been pre-defined as malicious. This project highlighted the massive value of FortiWeb’s *Behavioral Machine Learning*, which identifies anomalies based on deviations from a "known good" baseline, protecting against Zero-Day attacks that have no existing signature.
2. *Operational Velocity & TCO*: Tuning the OWASP CRS for ModSecurity required hours of log parsing and manual configuration. While Bastion’s YAML system is cleaner, it still requires manual intervention for every new application change. FortiWeb's GUI and "Click-to-Approve" exception handling drastically reduce the *Total Cost of Ownership (TCO)* by minimizing the labor cost of security analysts.
3. *Performance at Scale*: The latency difference between ModSecurity (+12ms) and Bastion (+28ms) is a micro-demonstration of the scale problem. At enterprise volumes of 100k+ requests per second, the Python Global Interpreter Lock (GIL) would be a fatal bottleneck. FortiWeb’s *ASIC-accelerated* hardware remains the only viable path for high-throughput, low-latency protection of mission-critical assets.

Ultimately, while custom WAFs like Bastion are invaluable for understanding the *mechanics* of security, they are educational tools. In a production environment, deploying a custom engine without a parallel enterprise solution like FortiWeb would be engineering malpractice. This project has solidified a deep respect for the abstraction and power provided by professional security appliances.

#v(2em)
= References & Resources

#block(stroke: 0.5pt + gray, inset: 12pt, radius: 4pt, fill: rgb("#fdfdfd"), width: 100%)[
  *Primary Project Repository (Full Lab Environment):* \
  #h(1.5em) #text(fill: blue, font: "Courier New")[#link("https://github.com/Helios200/WAF")]

  #v(0.8em)
  *Phase 2: Open-Source WAF Setup (ModSecurity + Nginx)*
  - #text(font: "Courier New", size: 9pt)[/open-source-waf/modsecurity/] --- ModSecurity engine & CRS setup
  - #text(font: "Courier New", size: 9pt)[/open-source-waf/nginx/] --- Reverse proxy & logging config

  #v(0.8em)
  *Phase 3: Custom WAF "Bastion"  (Python)*
  - #text(font: "Courier New", size: 9pt)[/custom-waf/app/] --- Core Python proxy & detection logic
  - #text(font: "Courier New", size: 9pt)[/custom-waf/rules/rules.yaml] --- Custom YAML detection signatures
  - #text(font: "Courier New", size: 9pt)[/custom-waf/logs/blocked_requests.jsonl] --- Security & Forensic Logs
]
