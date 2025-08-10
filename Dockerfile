# Multi-stage build for Options Volatility Trading Engine
FROM python:3.11-slim as builder

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PIP_NO_CACHE_DIR=1
ENV PIP_DISABLE_PIP_VERSION_CHECK=1

# Install system dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    libpq-dev \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Create virtual environment
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Copy requirements and install Python dependencies
COPY requirements-dev.txt /tmp/requirements-dev.txt
COPY options_volatility_engine/requirements.txt /tmp/requirements.txt

# Install production dependencies
RUN pip install --upgrade pip setuptools wheel
RUN pip install -r /tmp/requirements.txt

# Install development dependencies (for testing and debugging)
RUN pip install -r /tmp/requirements-dev.txt

# Production stage
FROM python:3.11-slim as production

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PATH="/opt/venv/bin:$PATH"

# Install runtime system dependencies
RUN apt-get update && apt-get install -y \
    libpq5 \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy virtual environment from builder stage
COPY --from=builder /opt/venv /opt/venv

# Create non-root user for security
RUN groupadd -r options_trader && useradd -r -g options_trader options_trader

# Create application directory
WORKDIR /app

# Copy application code
COPY --chown=options_trader:options_trader . /app/

# Create necessary directories
RUN mkdir -p /app/logs /app/data /app/config && \
    chown -R options_trader:options_trader /app

# Switch to non-root user
USER options_trader

# Expose ports
EXPOSE 8000 8001

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Default command
CMD ["python", "-m", "uvicorn", "options_volatility_engine.main_data_pipeline:app", "--host", "0.0.0.0", "--port", "8000"]

# Development stage
FROM python:3.11-slim as development

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PATH="/opt/venv/bin:$PATH"
ENV ENVIRONMENT=development
ENV DEBUG=true

# Install system dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    libpq-dev \
    curl \
    git \
    vim \
    && rm -rf /var/lib/apt/lists/*

# Create virtual environment
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Copy requirements and install dependencies
COPY requirements-dev.txt /tmp/requirements-dev.txt
COPY options_volatility_engine/requirements.txt /tmp/requirements.txt

# Install all dependencies
RUN pip install --upgrade pip setuptools wheel
RUN pip install -r /tmp/requirements.txt
RUN pip install -r /tmp/requirements-dev.txt

# Create non-root user
RUN groupadd -r options_trader && useradd -r -g options_trader options_trader

# Create application directory
WORKDIR /app

# Copy application code
COPY --chown=options_trader:options_trader . /app/

# Create necessary directories
RUN mkdir -p /app/logs /app/data /app/config && \
    chown -R options_trader:options_trader /app

# Switch to non-root user
USER options_trader

# Expose ports
EXPOSE 8000 8001

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Default command with hot reload
CMD ["python", "-m", "uvicorn", "options_volatility_engine.main_data_pipeline:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]

# Testing stage
FROM python:3.11-slim as testing

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PATH="/opt/venv/bin:$PATH"
ENV ENVIRONMENT=testing
ENV TESTING=true

# Install system dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    libpq-dev \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Create virtual environment
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Copy requirements and install dependencies
COPY requirements-dev.txt /tmp/requirements-dev.txt
COPY options_volatility_engine/requirements.txt /tmp/requirements.txt

# Install all dependencies
RUN pip install --upgrade pip setuptools wheel
RUN pip install -r /tmp/requirements.txt
RUN pip install -r /tmp/requirements-dev.txt

# Create non-root user
RUN groupadd -r options_trader && useradd -r -g options_trader options_trader

# Create application directory
WORKDIR /app

# Copy application code
COPY --chown=options_trader:options_trader . /app/

# Create necessary directories
RUN mkdir -p /app/logs /app/data /app/config && \
    chown -R options_trader:options_trader /app

# Switch to non-root user
USER options_trader

# Expose ports
EXPOSE 8000 8001

# Default command for testing
CMD ["python", "-m", "pytest", "-v", "--cov=options_volatility_engine", "--cov-report=html", "--cov-report=term-missing"]
