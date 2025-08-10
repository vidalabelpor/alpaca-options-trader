#!/usr/bin/env python3
"""
Setup script for Options Volatility Trading Engine
"""

from setuptools import setup, find_packages
import os

# Read the README file for long description
def read_readme():
    with open("README.md", "r", encoding="utf-8") as fh:
        return fh.read()

# Read requirements from requirements.txt
def read_requirements():
    requirements_path = os.path.join(os.path.dirname(__file__), "options_volatility_engine", "requirements.txt")
    if os.path.exists(requirements_path):
        with open(requirements_path, "r", encoding="utf-8") as fh:
            return [line.strip() for line in fh if line.strip() and not line.startswith("#")]
    return []

setup(
    name="options-volatility-engine",
    version="1.0.0",
    author="Your Name",
    author_email="your.email@example.com",
    description="Institutional-grade algorithmic options trading system for volatility arbitrage and premium selling strategies",
    long_description=read_readme(),
    long_description_content_type="text/markdown",
    url="https://github.com/yourusername/options-volatility-engine",
    project_urls={
        "Bug Reports": "https://github.com/yourusername/options-volatility-engine/issues",
        "Source": "https://github.com/yourusername/options-volatility-engine",
        "Documentation": "https://github.com/yourusername/options-volatility-engine#readme",
    },
    packages=find_packages(),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Financial and Insurance Industry",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Office/Business :: Financial :: Investment",
        "Topic :: Scientific/Engineering :: Information Analysis",
        "Topic :: Software Development :: Libraries :: Python Modules",
    ],
    python_requires=">=3.8",
    install_requires=read_requirements(),
    extras_require={
        "dev": [
            "pytest>=7.0.0",
            "pytest-cov>=4.0.0",
            "pytest-mock>=3.10.0",
            "black>=22.0.0",
            "flake8>=5.0.0",
            "mypy>=1.0.0",
            "pre-commit>=2.20.0",
        ],
        "docs": [
            "sphinx>=5.0.0",
            "sphinx-rtd-theme>=1.0.0",
            "myst-parser>=0.18.0",
        ],
        "backtesting": [
            "empyrical>=0.5.0",
            "pyfolio>=0.9.2",
        ],
    },
    entry_points={
        "console_scripts": [
            "options-engine=options_volatility_engine.main_data_pipeline:main",
            "risk-dashboard=risk_engine.core_risk_engine:main",
            "backtest=backtesting.backtest_engine:main",
        ],
    },
    include_package_data=True,
    package_data={
        "": ["*.yaml", "*.yml", "*.json", "*.sql"],
    },
    zip_safe=False,
    keywords=[
        "options",
        "trading",
        "volatility",
        "greeks",
        "risk-management",
        "algorithmic-trading",
        "finance",
        "quantitative-trading",
        "black-scholes",
        "implied-volatility",
    ],
)
