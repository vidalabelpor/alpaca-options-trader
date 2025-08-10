# 🚀 Deployment Guide - Options Volatility Trading Engine

## Overview

This guide covers the complete deployment process for the Options Volatility Trading Engine, from local development setup to production deployment.

## 📋 Prerequisites

### System Requirements
- **OS**: Linux (Ubuntu 20.04+), macOS 12+, Windows 10+ (WSL2 recommended)
- **Python**: 3.8 or higher
- **Memory**: Minimum 8GB RAM, 16GB+ recommended
- **Storage**: 50GB+ available space (SSD recommended)
- **Network**: Stable internet connection for market data

### Software Dependencies
- **Python 3.8+**: Core runtime environment
- **PostgreSQL 12+**: Primary database
- **Redis 6+**: Caching and real-time data
- **Git**: Version control
- **Docker** (optional): Containerized deployment

### API Keys Required
- **Alpaca Markets**: Trading and market data
- **Polygon.io**: Options market data
- **Database**: PostgreSQL credentials
- **Redis**: Connection details

## 🛠️ Local Development Setup

### 1. Clone Repository
```bash
git clone https://github.com/yourusername/options-volatility-engine.git
cd options-volatility-engine
```

### 2. Create Virtual Environment
```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# On macOS/Linux:
source venv/bin/activate
# On Windows:
venv\Scripts\activate
```

### 3. Install Dependencies
```bash
# Install development dependencies
pip install -e ".[dev]"

# Or install specific components
pip install -r options_volatility_engine/requirements.txt
pip install -r requirements-dev.txt  # If available
```

### 4. Environment Configuration
```bash
# Copy environment template
cp .env.example .env

# Edit .env file with your configuration
nano .env
```

#### Environment Variables
```bash
# Database Configuration
DATABASE_URL=postgresql://username:password@localhost:5432/options_engine
REDIS_URL=redis://localhost:6379

# API Keys
ALPACA_API_KEY=your_alpaca_api_key
ALPACA_SECRET_KEY=your_alpaca_secret_key
POLYGON_API_KEY=your_polygon_api_key

# Risk Configuration
MAX_POSITION_SIZE=10
MAX_PORTFOLIO_POSITIONS=20
MAX_DAILY_LOSS=500.0
MAX_DRAWDOWN=0.20

# Logging
LOG_LEVEL=INFO
LOG_FILE=logs/trading_engine.log

# Monitoring
ENABLE_MONITORING=true
METRICS_PORT=8000
```

### 5. Database Setup
```bash
# Install PostgreSQL (Ubuntu)
sudo apt update
sudo apt install postgresql postgresql-contrib

# Start PostgreSQL service
sudo systemctl start postgresql
sudo systemctl enable postgresql

# Create database and user
sudo -u postgres psql
CREATE DATABASE options_engine;
CREATE USER options_user WITH PASSWORD 'secure_password';
GRANT ALL PRIVILEGES ON DATABASE options_engine TO options_user;
\q

# Run database initialization script
psql -U options_user -d options_engine -f scripts/init_database.sql
```

### 6. Redis Setup
```bash
# Install Redis (Ubuntu)
sudo apt install redis-server

# Start Redis service
sudo systemctl start redis-server
sudo systemctl enable redis-server

# Test Redis connection
redis-cli ping
# Should return: PONG
```

### 7. Verify Installation
```bash
# Run tests to verify setup
python -m pytest

# Test individual components
python test_risk_engine.py
python test_greeks_engine.py
python test_execution_engine.py
```

## 🐳 Docker Deployment

### 1. Docker Compose Setup
Create `docker-compose.yml`:

```yaml
version: '3.8'

services:
  postgres:
    image: postgres:13
    environment:
      POSTGRES_DB: options_engine
      POSTGRES_USER: options_user
      POSTGRES_PASSWORD: secure_password
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data
      - ./scripts/init_database.sql:/docker-entrypoint-initdb.d/init.sql

  redis:
    image: redis:6-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data

  trading_engine:
    build: .
    environment:
      - DATABASE_URL=postgresql://options_user:secure_password@postgres:5432/options_engine
      - REDIS_URL=redis://redis:6379
      - ALPACA_API_KEY=${ALPACA_API_KEY}
      - ALPACA_SECRET_KEY=${ALPACA_SECRET_KEY}
      - POLYGON_API_KEY=${POLYGON_API_KEY}
    depends_on:
      - postgres
      - redis
    volumes:
      - ./logs:/app/logs
      - ./config:/app/config

volumes:
  postgres_data:
  redis_data:
```

### 2. Dockerfile
Create `Dockerfile`:

```dockerfile
FROM python:3.9-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    postgresql-client \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python dependencies
COPY options_volatility_engine/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create logs directory
RUN mkdir -p logs

# Expose port
EXPOSE 8000

# Run the application
CMD ["python", "options_volatility_engine/main_data_pipeline.py"]
```

### 3. Docker Deployment Commands
```bash
# Build and start services
docker-compose up -d

# View logs
docker-compose logs -f trading_engine

# Stop services
docker-compose down

# Rebuild and restart
docker-compose up -d --build
```

## 🚀 Production Deployment

### 1. Server Preparation
```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install required packages
sudo apt install -y python3 python3-pip python3-venv postgresql redis-server nginx

# Create application user
sudo useradd -m -s /bin/bash trading_user
sudo usermod -aG sudo trading_user
```

### 2. Application Deployment
```bash
# Switch to application user
sudo su - trading_user

# Clone repository
git clone https://github.com/yourusername/options-volatility-engine.git
cd options-volatility-engine

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -e ".[prod]"

# Configure environment
cp .env.example .env
nano .env  # Edit with production values
```

### 3. Systemd Service Setup
Create `/etc/systemd/system/trading-engine.service`:

```ini
[Unit]
Description=Options Volatility Trading Engine
After=network.target postgresql.service redis-server.service

[Service]
Type=simple
User=trading_user
WorkingDirectory=/home/trading_user/options-volatility-engine
Environment=PATH=/home/trading_user/options-volatility-engine/venv/bin
ExecStart=/home/trading_user/options-volatility-engine/venv/bin/python main_data_pipeline.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

### 4. Service Management
```bash
# Enable and start service
sudo systemctl enable trading-engine
sudo systemctl start trading-engine

# Check status
sudo systemctl status trading-engine

# View logs
sudo journalctl -u trading-engine -f
```

### 5. Nginx Configuration
Create `/etc/nginx/sites-available/trading-engine`:

```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    location /static/ {
        alias /home/trading_user/options-volatility-engine/static/;
    }
}
```

### 6. SSL Configuration (Let's Encrypt)
```bash
# Install Certbot
sudo apt install certbot python3-certbot-nginx

# Obtain SSL certificate
sudo certbot --nginx -d your-domain.com

# Auto-renewal
sudo crontab -e
# Add: 0 12 * * * /usr/bin/certbot renew --quiet
```

## 🔧 Configuration Management

### 1. Environment-Specific Configs
```bash
# Development
.env.development

# Staging
.env.staging

# Production
.env.production
```

### 2. Configuration Validation
```bash
# Validate configuration
python -c "from options_volatility_engine.config import validate_config; validate_config()"

# Test database connection
python -c "from options_volatility_engine.database import test_connection; test_connection()"
```

### 3. Secrets Management
```bash
# Use environment variables for secrets
export ALPACA_API_KEY="your_key"
export ALPACA_SECRET_KEY="your_secret"

# Or use a secrets manager
# AWS Secrets Manager, HashiCorp Vault, etc.
```

## 📊 Monitoring & Logging

### 1. Logging Configuration
```python
# logging_config.py
import logging
import logging.handlers

def setup_logging():
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.handlers.RotatingFileHandler(
                'logs/trading_engine.log',
                maxBytes=10*1024*1024,  # 10MB
                backupCount=5
            ),
            logging.StreamHandler()
        ]
    )
```

### 2. Health Checks
```python
# health_check.py
def health_check():
    """Perform system health check"""
    checks = {
        'database': check_database_connection(),
        'redis': check_redis_connection(),
        'api_keys': check_api_keys(),
        'risk_engine': check_risk_engine(),
    }
    return all(checks.values()), checks
```

### 3. Metrics Collection
```python
# metrics.py
from prometheus_client import Counter, Histogram, Gauge

# Define metrics
trades_total = Counter('trades_total', 'Total number of trades')
trade_latency = Histogram('trade_latency_seconds', 'Trade execution latency')
risk_score = Gauge('risk_score', 'Current portfolio risk score')
```

## 🔒 Security Configuration

### 1. Firewall Setup
```bash
# Configure UFW firewall
sudo ufw allow ssh
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw allow 5432/tcp  # PostgreSQL (restrict to internal network)
sudo ufw allow 6379/tcp  # Redis (restrict to internal network)
sudo ufw enable
```

### 2. Database Security
```sql
-- Restrict database access
REVOKE ALL ON ALL TABLES IN SCHEMA public FROM PUBLIC;
GRANT CONNECT ON DATABASE options_engine TO options_user;
GRANT USAGE ON SCHEMA public TO options_user;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO options_user;
```

### 3. API Security
```python
# Rate limiting
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

limiter = Limiter(
    app,
    key_func=get_remote_address,
    default_limits=["200 per day", "50 per hour"]
)
```

## 📈 Performance Optimization

### 1. Database Optimization
```sql
-- Create indexes for performance
CREATE INDEX idx_quotes_timestamp ON quotes(timestamp);
CREATE INDEX idx_trades_symbol ON trades(symbol);
CREATE INDEX idx_positions_symbol ON positions(symbol);

-- Partition large tables
CREATE TABLE quotes_2024 PARTITION OF quotes
FOR VALUES FROM ('2024-01-01') TO ('2025-01-01');
```

### 2. Redis Optimization
```bash
# Redis configuration
maxmemory 2gb
maxmemory-policy allkeys-lru
save 900 1
save 300 10
save 60 10000
```

### 3. Application Optimization
```python
# Connection pooling
from psycopg2.pool import SimpleConnectionPool

pool = SimpleConnectionPool(
    minconn=1,
    maxconn=20,
    host='localhost',
    database='options_engine',
    user='options_user',
    password='secure_password'
)

# Async processing
import asyncio
import aiohttp

async def process_quotes(quotes):
    async with aiohttp.ClientSession() as session:
        tasks = [process_quote(session, quote) for quote in quotes]
        await asyncio.gather(*tasks)
```

## 🚨 Troubleshooting

### 1. Common Issues

#### Database Connection Errors
```bash
# Check PostgreSQL status
sudo systemctl status postgresql

# Check connection
psql -U options_user -d options_engine -h localhost

# Check logs
sudo tail -f /var/log/postgresql/postgresql-13-main.log
```

#### Redis Connection Issues
```bash
# Check Redis status
sudo systemctl status redis-server

# Test connection
redis-cli ping

# Check logs
sudo tail -f /var/log/redis/redis-server.log
```

#### Application Errors
```bash
# Check application logs
tail -f logs/trading_engine.log

# Check systemd logs
sudo journalctl -u trading-engine -f

# Check system resources
htop
df -h
free -h
```

### 2. Performance Issues
```bash
# Monitor system resources
htop
iotop
nethogs

# Check database performance
sudo -u postgres pg_stat_statements

# Monitor Redis memory usage
redis-cli info memory
```

### 3. Recovery Procedures
```bash
# Restart services
sudo systemctl restart trading-engine
sudo systemctl restart postgresql
sudo systemctl restart redis-server

# Clear Redis cache (if needed)
redis-cli FLUSHALL

# Restore from backup
pg_restore -U options_user -d options_engine backup.dump
```

## 🔄 Backup & Recovery

### 1. Database Backup
```bash
# Create backup script
#!/bin/bash
BACKUP_DIR="/backups/database"
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_FILE="$BACKUP_DIR/options_engine_$DATE.sql"

pg_dump -U options_user -d options_engine > "$BACKUP_FILE"
gzip "$BACKUP_FILE"

# Keep only last 7 days of backups
find "$BACKUP_DIR" -name "*.sql.gz" -mtime +7 -delete
```

### 2. Configuration Backup
```bash
# Backup configuration files
tar -czf config_backup_$(date +%Y%m%d).tar.gz config/ .env

# Backup logs
tar -czf logs_backup_$(date +%Y%m%d).tar.gz logs/
```

### 3. Disaster Recovery
```bash
# Restore database
psql -U options_user -d options_engine < backup.sql

# Restore configuration
tar -xzf config_backup_YYYYMMDD.tar.gz

# Restart services
sudo systemctl restart trading-engine
```

## 📚 Additional Resources

### Documentation
- [Architecture Guide](ARCHITECTURE.md)
- [API Documentation](API.md)
- [Contributing Guide](CONTRIBUTING.md)

### Support
- [GitHub Issues](https://github.com/yourusername/options-volatility-engine/issues)
- [GitHub Discussions](https://github.com/yourusername/options-volatility-engine/discussions)
- [Wiki](https://github.com/yourusername/options-volatility-engine/wiki)

### Monitoring Tools
- **Prometheus**: Metrics collection
- **Grafana**: Visualization and dashboards
- **ELK Stack**: Log aggregation and analysis
- **Sentry**: Error tracking and monitoring

---

## 🎯 Deployment Checklist

### Pre-Deployment
- [ ] All tests passing
- [ ] Environment variables configured
- [ ] Database initialized
- [ ] Redis running
- [ ] API keys valid
- [ ] Firewall configured

### Deployment
- [ ] Application deployed
- [ ] Services started
- [ ] Health checks passing
- [ ] Monitoring configured
- [ ] Logs accessible
- [ ] Backup configured

### Post-Deployment
- [ ] Performance monitoring
- [ ] Error rate monitoring
- [ ] Resource usage monitoring
- [ ] Security monitoring
- [ ] Documentation updated
- [ ] Team notified

---

*This deployment guide is maintained by the development team and updated as the system evolves.*
