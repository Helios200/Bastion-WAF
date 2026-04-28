# Target: OWASP Juice Shop

This directory contains documentation about the target vulnerable application.

## Overview

OWASP Juice Shop is a deliberately vulnerable web application used in this lab to demonstrate security flaws and WAF effectiveness.

## Vulnerabilities

The application contains intentional vulnerabilities including:

- **SQL Injection**: User input not properly sanitized in database queries
- **Cross-Site Scripting (XSS)**: Unsanitized output reflected back to users
- **Path Traversal**: Ability to access files outside intended directories
- **Authentication Bypass**: Weak authentication mechanisms
- **Security Misconfiguration**: Exposed sensitive endpoints

## Access

- **Direct (Unprotected)**: `http://localhost:3000`
- **Via ModSecurity WAF**: `http://localhost:8081`
- **Via Custom Python WAF**: `http://localhost:8082`

## Documentation

See the main README.md in the root directory for detailed setup and testing instructions.
