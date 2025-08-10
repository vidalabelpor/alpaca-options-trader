# Options Volatility Trading Engine - Makefile
# Provides easy commands for building, testing, deploying, and managing the project

.PHONY: help install test lint format clean build docker-build docker-run docker-stop docker-logs docker-clean
.PHONY: setup-dev setup-prod run-dev run-prod migrate seed backup restore logs monitor health
.PHONY: security-check performance-test stress-test backtest deploy rollback

# Default target
.DEFAULT_GOAL := help

# Variables
PYTHON := python3
PIP := pip3
PYTEST := pytest
DOCKER := docker
DOCKER_COMPOSE := docker-compose
PROJECT_NAME := options-volatility-engine
VERSION := $(shell grep 'version=' setup.py | cut -d"'" -f2)

# Colors for output
RED := \033[0;31m
GREEN := \033[0;32m
YELLOW := \033[1;33m
BLUE := \033[0;34m
NC := \033[0m # No Color

help: ## Show this help message
	@echo "$(BLUE)Options Volatility Trading Engine - Available Commands$(NC)"
	@echo ""
	@awk 'BEGIN {FS = ":.*?## "} /^[a-zA-Z_-]+:.*?## / {printf "$(GREEN)%-20s$(NC) %s\n", $$1, $$2}' $(MAKEFILE_LIST)
	@echo ""
	@echo "$(YELLOW)Quick Start:$(NC)"
	@echo "  make setup-dev    # Set up development environment"
	@echo "  make run-dev      # Run in development mode"
	@echo "  make test         # Run all tests"
	@echo "  make docker-run   # Run with Docker Compose"

# =============================================================================
# DEVELOPMENT SETUP
# =============================================================================

setup-dev: ## Set up development environment
	@echo "$(BLUE)Setting up development environment...$(NC)"
	$(PYTHON) -m venv venv
	. venv/bin/activate && $(PIP) install --upgrade pip setuptools wheel
	. venv/bin/activate && $(PIP) install -r requirements-dev.txt
	. venv/bin/activate && $(PIP) install -e .
	@echo "$(GREEN)Development environment setup complete!$(NC)"
	@echo "$(YELLOW)Activate with: source venv/bin/activate$(NC)"

setup-prod: ## Set up production environment
	@echo "$(BLUE)Setting up production environment...$(NC)"
	$(PYTHON) -m venv venv_prod
	. venv_prod/bin/activate && $(PIP) install --upgrade pip setuptools wheel
	. venv_prod/bin/activate && $(PIP) install -r options_volatility_engine/requirements.txt
	. venv_prod/bin/activate && $(PIP) install -e .
	@echo "$(GREEN)Production environment setup complete!$(NC)"

install: ## Install the package in development mode
	@echo "$(BLUE)Installing package in development mode...$(NC)"
	$(PIP) install -e .
	@echo "$(GREEN)Package installed successfully!$(NC)"

# =============================================================================
# TESTING AND QUALITY
# =============================================================================

test: ## Run all tests
	@echo "$(BLUE)Running tests...$(NC)"
	$(PYTEST) -v --cov=options_volatility_engine --cov-report=html --cov-report=term-missing
	@echo "$(GREEN)Tests completed!$(NC)"

test-unit: ## Run unit tests only
	@echo "$(BLUE)Running unit tests...$(NC)"
	$(PYTEST) -v --cov=options_volatility_engine.unit --cov-report=term-missing

test-integration: ## Run integration tests only
	@echo "$(BLUE)Running integration tests...$(NC)"
	$(PYTEST) -v --cov=options_volatility_engine.integration --cov-report=term-missing

test-performance: ## Run performance tests
	@echo "$(BLUE)Running performance tests...$(NC)"
	$(PYTEST) -v test_performance.py -m "performance"

test-security: ## Run security tests
	@echo "$(BLUE)Running security tests...$(NC)"
	$(PYTEST) -v test_security.py -m "security"

lint: ## Run linting and code quality checks
	@echo "$(BLUE)Running linting checks...$(NC)"
	flake8 options_volatility_engine/ tests/
	mypy options_volatility_engine/
	bandit -r options_volatility_engine/
	@echo "$(GREEN)Linting completed!$(NC)"

format: ## Format code with Black
	@echo "$(BLUE)Formatting code...$(NC)"
	black options_volatility_engine/ tests/
	isort options_volatility_engine/ tests/
	@echo "$(GREEN)Code formatting completed!$(NC)"

format-check: ## Check code formatting without making changes
	@echo "$(BLUE)Checking code formatting...$(NC)"
	black --check options_volatility_engine/ tests/
	isort --check-only options_volatility_engine/ tests/
	@echo "$(GREEN)Code formatting check completed!$(NC)"

# =============================================================================
# DOCKER OPERATIONS
# =============================================================================

docker-build: ## Build Docker images
	@echo "$(BLUE)Building Docker images...$(NC)"
	$(DOCKER_COMPOSE) build
	@echo "$(GREEN)Docker images built successfully!$(NC)"

docker-build-prod: ## Build production Docker image
	@echo "$(BLUE)Building production Docker image...$(NC)"
	$(DOCKER) build --target production -t $(PROJECT_NAME):$(VERSION) .
	$(DOCKER) tag $(PROJECT_NAME):$(VERSION) $(PROJECT_NAME):latest
	@echo "$(GREEN)Production Docker image built successfully!$(NC)"

docker-run: ## Run with Docker Compose
	@echo "$(BLUE)Starting services with Docker Compose...$(NC)"
	$(DOCKER_COMPOSE) up -d
	@echo "$(GREEN)Services started!$(NC)"
	@echo "$(YELLOW)View logs with: make docker-logs$(NC)"

docker-run-dev: ## Run development environment with Docker
	@echo "$(BLUE)Starting development environment...$(NC)"
	$(DOCKER_COMPOSE) -f docker-compose.yml -f docker-compose.dev.yml up -d
	@echo "$(GREEN)Development environment started!$(NC)"

docker-stop: ## Stop Docker Compose services
	@echo "$(BLUE)Stopping services...$(NC)"
	$(DOCKER_COMPOSE) down
	@echo "$(GREEN)Services stopped!$(NC)"

docker-logs: ## View Docker Compose logs
	$(DOCKER_COMPOSE) logs -f

docker-logs-app: ## View application logs only
	$(DOCKER_COMPOSE) logs -f options_engine

docker-clean: ## Clean up Docker resources
	@echo "$(BLUE)Cleaning up Docker resources...$(NC)"
	$(DOCKER_COMPOSE) down -v --remove-orphans
	$(DOCKER) system prune -f
	@echo "$(GREEN)Docker cleanup completed!$(NC)"

# =============================================================================
# APPLICATION OPERATIONS
# =============================================================================

run-dev: ## Run in development mode
	@echo "$(BLUE)Starting development server...$(NC)"
	uvicorn options_volatility_engine.main_data_pipeline:app --host 0.0.0.0 --port 8000 --reload

run-prod: ## Run in production mode
	@echo "$(BLUE)Starting production server...$(NC)"
	uvicorn options_volatility_engine.main_data_pipeline:app --host 0.0.0.0 --port 8000 --workers 4

migrate: ## Run database migrations
	@echo "$(BLUE)Running database migrations...$(NC)"
	alembic upgrade head
	@echo "$(GREEN)Database migrations completed!$(NC)"

seed: ## Seed database with initial data
	@echo "$(BLUE)Seeding database...$(NC)"
	$(PYTHON) scripts/seed_database.py
	@echo "$(GREEN)Database seeding completed!$(NC)"

# =============================================================================
# MONITORING AND MAINTENANCE
# =============================================================================

logs: ## View application logs
	@echo "$(BLUE)Viewing application logs...$(NC)"
	tail -f logs/trading_engine.log

monitor: ## Monitor system resources
	@echo "$(BLUE)Monitoring system resources...$(NC)"
	htop

health: ## Check system health
	@echo "$(BLUE)Checking system health...$(NC)"
	curl -f http://localhost:8000/health || echo "$(RED)Health check failed$(NC)"

status: ## Show system status
	@echo "$(BLUE)System Status:$(NC)"
	@echo "Application: $$(curl -s http://localhost:8000/health | jq -r '.status' 2>/dev/null || echo 'Unknown')"
	@echo "Database: $$(pg_isready -h localhost -p 5432 >/dev/null 2>&1 && echo 'Connected' || echo 'Disconnected')"
	@echo "Redis: $$(redis-cli ping 2>/dev/null | grep -q PONG && echo 'Connected' || echo 'Disconnected')"

# =============================================================================
# BACKUP AND RECOVERY
# =============================================================================

backup: ## Create database backup
	@echo "$(BLUE)Creating database backup...$(NC)"
	mkdir -p backups
	pg_dump -h localhost -U options_trader -d options_trading_engine > backups/backup_$(shell date +%Y%m%d_%H%M%S).sql
	@echo "$(GREEN)Database backup created!$(NC)"

restore: ## Restore database from backup
	@echo "$(RED)WARNING: This will overwrite the current database!$(NC)"
	@read -p "Enter backup filename: " backup_file; \
	psql -h localhost -U options_trader -d options_trading_engine < backups/$$backup_file
	@echo "$(GREEN)Database restore completed!$(NC)"

# =============================================================================
# SECURITY AND PERFORMANCE
# =============================================================================

security-check: ## Run security checks
	@echo "$(BLUE)Running security checks...$(NC)"
	safety check
	bandit -r options_volatility_engine/
	@echo "$(GREEN)Security checks completed!$(NC)"

performance-test: ## Run performance tests
	@echo "$(BLUE)Running performance tests...$(NC)"
	$(PYTHON) -m pytest test_performance.py -v
	@echo "$(GREEN)Performance tests completed!$(NC)"

stress-test: ## Run stress tests
	@echo "$(BLUE)Running stress tests...$(NC)"
	$(PYTHON) scripts/stress_test.py
	@echo "$(GREEN)Stress tests completed!$(NC)"

# =============================================================================
# BACKTESTING
# =============================================================================

backtest: ## Run backtesting
	@echo "$(BLUE)Running backtesting...$(NC)"
	$(PYTHON) -m backtesting.backtest_engine
	@echo "$(GREEN)Backtesting completed!$(NC)"

backtest-strategy: ## Run backtesting for specific strategy
	@echo "$(BLUE)Running strategy backtesting...$(NC)"
	@read -p "Enter strategy name: " strategy; \
	$(PYTHON) -m backtesting.strategy_tester --strategy $$strategy
	@echo "$(GREEN)Strategy backtesting completed!$(NC)"

# =============================================================================
# DEPLOYMENT
# =============================================================================

deploy: ## Deploy to production
	@echo "$(BLUE)Deploying to production...$(NC)"
	@echo "$(YELLOW)This will deploy the current version to production$(NC)"
	@read -p "Are you sure? (y/N): " confirm; \
	if [ "$$confirm" = "y" ]; then \
		$(DOCKER_COMPOSE) -f docker-compose.prod.yml up -d; \
		echo "$(GREEN)Deployment completed!$(NC)"; \
	else \
		echo "$(YELLOW)Deployment cancelled$(NC)"; \
	fi

rollback: ## Rollback to previous version
	@echo "$(BLUE)Rolling back to previous version...$(NC)"
	@echo "$(YELLOW)This will rollback to the previous production version$(NC)"
	@read -p "Are you sure? (y/N): " confirm; \
	if [ "$$confirm" = "y" ]; then \
		$(DOCKER_COMPOSE) -f docker-compose.prod.yml down; \
		$(DOCKER) tag $(PROJECT_NAME):previous $(PROJECT_NAME):latest; \
		$(DOCKER_COMPOSE) -f docker-compose.prod.yml up -d; \
		echo "$(GREEN)Rollback completed!$(NC)"; \
	else \
		echo "$(YELLOW)Rollback cancelled$(NC)"; \
	fi

# =============================================================================
# CLEANUP
# =============================================================================

clean: ## Clean up project files
	@echo "$(BLUE)Cleaning up project files...$(NC)"
	find . -type f -name "*.pyc" -delete
	find . -type d -name "__pycache__" -delete
	find . -type d -name "*.egg-info" -exec rm -rf {} +
	find . -type d -name ".pytest_cache" -exec rm -rf {} +
	find . -type d -name "htmlcov" -exec rm -rf {} +
	find . -type f -name ".coverage" -delete
	@echo "$(GREEN)Cleanup completed!$(NC)"

clean-all: clean docker-clean ## Clean everything including Docker
	@echo "$(BLUE)Cleaning everything...$(NC)"
	rm -rf venv/ venv_prod/ logs/ data/ backups/
	@echo "$(GREEN)Complete cleanup finished!$(NC)"

# =============================================================================
# UTILITY COMMANDS
# =============================================================================

version: ## Show current version
	@echo "$(BLUE)Current version: $(VERSION)$(NC)"

check-deps: ## Check for outdated dependencies
	@echo "$(BLUE)Checking for outdated dependencies...$(NC)"
	$(PIP) list --outdated

update-deps: ## Update dependencies
	@echo "$(BLUE)Updating dependencies...$(NC)"
	$(PIP) install --upgrade -r requirements-dev.txt

shell: ## Open Python shell with project context
	@echo "$(BLUE)Opening Python shell...$(NC)"
	$(PYTHON) -i -c "import options_volatility_engine; print('Options Volatility Engine loaded!')"

docs: ## Generate documentation
	@echo "$(BLUE)Generating documentation...$(NC)"
	cd docs && make html
	@echo "$(GREEN)Documentation generated!$(NC)"

# =============================================================================
# DEVELOPMENT WORKFLOW
# =============================================================================

dev-setup: setup-dev install ## Complete development setup
	@echo "$(GREEN)Development environment ready!$(NC)"

dev-workflow: format lint test ## Run complete development workflow
	@echo "$(GREEN)Development workflow completed!$(NC)"

pre-commit: format lint test ## Run pre-commit checks
	@echo "$(GREEN)Pre-commit checks passed!$(NC)"

# =============================================================================
# PRODUCTION WORKFLOW
# =============================================================================

prod-setup: setup-prod install ## Complete production setup
	@echo "$(GREEN)Production environment ready!$(NC)"

prod-deploy: docker-build-prod deploy ## Build and deploy to production
	@echo "$(GREEN)Production deployment completed!$(NC)"

# =============================================================================
# MONITORING AND ALERTS
# =============================================================================

monitor-all: ## Monitor all system components
	@echo "$(BLUE)Monitoring all system components...$(NC)"
	@echo "Application Health:"
	@make health
	@echo ""
	@echo "System Status:"
	@make status
	@echo ""
	@echo "Resource Usage:"
	@make monitor

alert-check: ## Check for system alerts
	@echo "$(BLUE)Checking for system alerts...$(NC)"
	@if [ -f logs/alerts.log ]; then \
		tail -n 20 logs/alerts.log; \
	else \
		echo "No alerts log found"; \
	fi

# =============================================================================
# HELPERS
# =============================================================================

print-vars: ## Print important variables
	@echo "$(BLUE)Project Variables:$(NC)"
	@echo "Project Name: $(PROJECT_NAME)"
	@echo "Version: $(VERSION)"
	@echo "Python: $(PYTHON)"
	@echo "Pip: $(PIP)"

check-env: ## Check environment setup
	@echo "$(BLUE)Checking environment setup...$(NC)"
	@echo "Python version: $$($(PYTHON) --version)"
	@echo "Pip version: $$($(PIP) --version)"
	@echo "Docker version: $$($(DOCKER) --version)"
	@echo "Docker Compose version: $$($(DOCKER_COMPOSE) --version)"
	@echo "Virtual environment: $$(if [ -d "venv" ]; then echo "Active"; else echo "Not found"; fi)"
