# Installation Guide

## Prerequisites

- Docker and Docker Compose installed
- Git (for cloning the repository)
- Python 3.11+ (for running tests locally)
- ~5GB disk space for images

## System Requirements

- **OS**: Windows, macOS, or Linux
- **Memory**: Minimum 4GB RAM (8GB recommended)
- **CPU**: Multi-core processor
- **Network**: Ports 3000, 8081, 8082 must be available

## Installation Steps

### 1. Clone or Download the Repository

```bash
cd /path/to/waf-under-the-hood
```

### 2. Create Environment File

```bash
cp .env.example .env
```

Edit `.env` if you need to customize ports or other settings.

### 3. Build Docker Images

```bash
docker compose build --no-cache
```

This will build:
- OWASP Juice Shop (vulnerable application)
- ModSecurity WAF (open-source WAF)
- Custom Python WAF

### 4. Start the Lab

```bash
docker compose up -d
```

Wait for all containers to be healthy:

```bash
docker compose ps
```

Expected output:
```
NAME                   STATUS              PORTS
juice-shop             Up (healthy)        0.0.0.0:3000->3000/tcp
modsecurity-waf        Up (healthy)        0.0.0.0:8081->80/tcp
custom-waf             Up (healthy)        0.0.0.0:8082->8000/tcp
```

### 5. Verify Installation

Test each target:

```bash
# Unprotected
curl http://localhost:3000

# ModSecurity WAF
curl http://localhost:8081

# Custom WAF
curl http://localhost:8082/waf/health
```

## Next Steps

1. Read the [Testing Guide](testing-guide.md) for attack instructions
2. Read the [Tuning Guide](tuning-guide.md) for configuration details
3. Check the main [README](../README.md) for usage examples

## Troubleshooting

### Port Already in Use

```bash
# Find process using port
lsof -i :3000
# or on Windows
netstat -ano | findstr :3000

# Kill process
kill -9 <PID>
```

### Images Won't Build

```bash
# Clean and rebuild
docker system prune -a
docker compose build --no-cache
```

### Container Logs

```bash
# View logs
docker compose logs -f custom-waf
docker compose logs -f modsecurity-waf
docker compose logs -f juice-shop

# Follow specific container
docker compose logs -f custom-waf --tail 50
```

### Health Check Failed

```bash
# Restart all services
docker compose restart

# Rebuild and start fresh
docker compose down
docker compose up -d --build
```

## Development Setup (Local Testing)

To run tests locally without Docker:

```bash
cd custom-waf
pip install -r requirements.txt
pytest tests/
```

## Cleanup

```bash
# Stop containers
docker compose down

# Remove all images
docker compose down --rmi all

# Clean up volumes
docker volume prune
```
