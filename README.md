# Bastion WAF: Under the Hood Engineering Project

## Mission Overview
This project is a 20-day security engineering mission to fundamentally understand web security by building and deploying a multi-layered WAF laboratory. The mission transitions from using commercial appliances (FortiWeb) to engineering a custom, high-performance WAF from scratch.

## Explore the dashboard locally

Use Python 3.11 or 3.12 and an activated virtual environment. Run the following from the repository root.

```sh
python -m pip install -r custom-waf/requirements.txt
python -m uvicorn preview:create_app --factory --app-dir custom-waf/app --host 127.0.0.1 --port 8322
```

Open the [read-only dashboard](http://127.0.0.1:8322/waf/dashboard). This launches only the dashboard and metrics routes. It reads the bundled log and rule definitions locally. It does not start Docker, forward traffic, generate requests, or contact a target.

* **Overview** shows up to 50 recent blocked entries from the last 256 KiB of the log. Open the [latest event](http://127.0.0.1:8322/waf/dashboard#latest) or select one of the ten most recent score bars to inspect its event. Search or filter by matched rule, then export just those results as CSV. The threshold line reflects the current configuration.
* **Rule coverage** groups enabled rules by category. Its counts describe the rule library, independently of whether a rule has been triggered.
* **Session metrics** shows outcomes since the current worker started. This isolated preview has zero traffic. The archived requests belong to earlier runs.
* **Auto refresh** checks for new summaries every five seconds while the dashboard is visible. Use the pause control for a stable view. The console omits payloads, user agents and query strings and masks source addresses to network prefixes. Keep the console private because request paths and incident metadata can still be sensitive.

Run the dashboard checks with `python -m pytest custom-waf/tests/test_dashboard.py -q`.

### Project Structure
```bash
.
├── custom-waf/             # Phase 3: Bastion WAF (Python)
│   ├── app/                # Core Proxy & Inspection Logic
│   ├── rules/              # Detection Signatures (YAML)
│   ├── logs/blocked_requests.jsonl # Forensic Security Logs (JSONL)
│   └── Dockerfile          # Containerization
├── open-source-waf/        # Phase 2: ModSecurity (OS-WAF)
│   ├── modsecurity/        # ModSec & CRS configurations
│   └── nginx/              # Reverse proxy setup
├── Rapport/                # Phase 4: Final Engineering Report
└── docker-compose.yml      # Lab Orchestration (Zero-Config)
```

---

## Architecture Overview

The environment consists of four main components running in a dedicated Docker bridge network (`waf-lab`):

1.  **Target**: [DVWA Port 3000](http://localhost:3000) (Damn Vulnerable Web App) - A baseline for testing vulnerabilities.
2.  **Open-Source WAF**: [ModSecurity Port 8081](http://localhost:8081) + OWASP Core Rule Set (CRS) running on Nginx.
3.  **Custom WAF**: [Bastion WAF Port 8082](http://localhost:8082) - A custom-engineered Python reverse proxy with a multi-stage detection engine.
4.  **Dashboard**: [Live Telemetry Port 8082/waf/dashboard](http://localhost:8082/waf/dashboard) - Real-time monitoring of blocked threats.

---

## Quick Start (Launch Instructions)

Follow these steps to deploy the entire lab environment:

### 1. Prerequisites
Ensure you have **Docker** and **Docker Compose** installed on your machine.

### 2. Deploy Containers
Run the following command in the root directory:
```bash
docker-compose up -d --build
```

### 3. Initialize the Target Database (REQUIRED)
DVWA requires a one-time database initialization before it can be used:
1.  Open your browser to: [http://localhost:3000/setup.php](http://localhost:3000/setup.php)
2.  Scroll to the bottom and click the **"Create / Reset Database"** button.
3.  You will be redirected to the login page.

### 4. Access Credentials
- **Username**: `admin`
- **Password**: `password`
- **Security Level**: Once logged in, go to the **"DVWA Security"** tab on the left and set it to **"Low"**.

---

## Testing the Defenses

To verify that the WAFs are correctly protecting the application, try these sample attacks:

### 1. SQL Injection (SQLi)
Access the following URL (or paste into the DVWA SQLi lab):
- **Bypass (Port 3000)**: [http://localhost:3000/vulnerabilities/sqli/?id=1' OR 1=1--&Submit=Submit](http://localhost:3000/vulnerabilities/sqli/?id=1' OR 1=1--&Submit=Submit) *(Should work)*
- **ModSecurity (Port 8081)**: [http://localhost:8081/vulnerabilities/sqli/?id=1' OR 1=1--&Submit=Submit](http://localhost:8081/vulnerabilities/sqli/?id=1' OR 1=1--&Submit=Submit) *(Should be BLOCKED)*
- **Bastion WAF (Port 8082)**: [http://localhost:8082/vulnerabilities/sqli/?id=1' OR 1=1--&Submit=Submit](http://localhost:8082/vulnerabilities/sqli/?id=1' OR 1=1--&Submit=Submit) *(Should be BLOCKED)*

### 2. Cross-Site Scripting (XSS)
- **ModSecurity (Port 8081)**: [http://localhost:8081/vulnerabilities/xss_r/?name=<script>alert(1)</script>](http://localhost:8081/vulnerabilities/xss_r/?name=<script>alert(1)</script>) *(Should be BLOCKED)*
- **Bastion WAF (Port 8082)**: [http://localhost:8082/vulnerabilities/xss_r/?name=<script>alert(1)</script>](http://localhost:8082/vulnerabilities/xss_r/?name=<script>alert(1)</script>) *(Should be BLOCKED)*

---

## Configuration & Tuning

The lab is designed to be flexible. You can use the **`.env`** file to customize the environment or even protect a completely different application.

### Protecting Your Own Application
If you want to use Bastion WAF to protect a different website or container:
1. Open the **`.env`** file in the root directory.
2. Modify the **`UPSTREAM_URL`** variable to point to your new target (e.g., `http://your-app:8080`).
3. Restart the environment: `docker-compose up -d`.

### Tuning Settings
- **`ANOMALY_THRESHOLD`**: Adjust the "Strictness" of the WAF (Default: 5).
- **`WAF_MODE`**: Set to `blocking` to drop requests, or `detection-only` to just log them.

---

## Final Report
A detailed engineering breakdown, including comparative analysis between FortiWeb, ModSecurity, and this custom implementation, is available in the **`/Rapport`** folder.

---
