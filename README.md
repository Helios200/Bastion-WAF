# WAF Lab: Building and Deploying a Custom WAF

Welcome to the **WAF Engineering Lab**. This project was developed to explore the internal mechanics of Web Application Firewalls (WAF) by deploying industry-standard protections and engineering a custom security engine from scratch.

---

##  Architecture Overview

The environment consists of four main components running in a dedicated Docker bridge network (`waf-lab`):

1.  **Target**: [DVWA](http://localhost:3000) (Damn Vulnerable Web App) - A baseline for testing vulnerabilities.
2.  **Open-Source WAF**: [ModSecurity](http://localhost:8081) + OWASP Core Rule Set (CRS) running on Nginx.
3.  **Custom WAF**: [Bastion WAF](http://localhost:8082) - A custom-engineered Python reverse proxy with a multi-stage detection engine.
4.  **Dashboard**: [Live Telemetry](http://localhost:8082/waf/dashboard) - Real-time monitoring of blocked threats.

---

##  Quick Start (Launch Instructions)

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

##  Testing the Defenses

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

##  Final Report
A detailed engineering breakdown, including comparative analysis between FortiWeb, ModSecurity, and this custom implementation, is available in the **`/Rapport`** folder.

---
*Created for the ENSAM Casablanca Cybersecurity Engineering Program.*
