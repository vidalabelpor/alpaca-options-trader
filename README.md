# Options Volatility Trading Engine

Institutional-grade algorithmic options trading system for volatility arbitrage and premium selling strategies.

## Features
- Real-time options data pipeline with validation
- Black-Scholes Greeks engine with portfolio aggregation
- Volatility regime detection and signal generation
- Risk management with position limits and automated halts
- Smart order execution with anti-slippage logic
- Comprehensive backtesting framework

## Quick Start
1. Install dependencies: `pip install -r requirements.txt`
2. Set up databases: `psql -U postgres -f scripts/init_database.sql`
3. Configure environment: `cp .env.example .env` and fill in values
4. Run data pipeline: `python main_data_pipeline.py`
5. Run tests: `python test_greeks_engine.py`

## Architecture
See documentation for detailed system architecture.

## Project Structure
```
alpaca-options-trader/
├── backtesting/                 # Backtesting framework
├── config/                      # Configuration files
├── options_volatility_engine/   # Core data pipeline
├── risk_engine/                 # Risk management system
├── strategy_modules/            # Trading strategies
│   ├── execution/              # Order execution
│   ├── greeks/                 # Options Greeks calculations
│   └── signals/                # Signal generation
├── scripts/                     # Database and utility scripts
└── tests/                      # Test suite
```

## Key Components

### Data Pipeline
- **Real-time feeds**: Polygon, Alpaca, and custom data sources
- **Data validation**: Implied volatility sanity checks, spread analysis
- **Time series storage**: PostgreSQL with Redis caching

### Risk Engine
- **Position monitoring**: Real-time P&L and Greeks tracking
- **Margin calculations**: Portfolio margin requirements
- **Automated halts**: Stop-loss and risk limit enforcement

### Execution Engine
- **Smart routing**: Best execution across multiple venues
- **Anti-slippage**: Market impact minimization
- **Fill monitoring**: Real-time trade confirmation

### Strategy Framework
- **Volatility arbitrage**: IV regime detection and exploitation
- **Premium selling**: Theta decay strategies
- **Delta hedging**: Dynamic portfolio rebalancing

## Configuration

### Environment Variables
Copy `.env.example` to `.env` and configure:
- API keys for data sources and brokers
- Database credentials
- Risk limits and thresholds
- Monitoring webhooks

### Database Setup
Initialize PostgreSQL database:
```bash
psql -U postgres -f scripts/init_database.sql
```

### Risk Limits
Configure in `config/risk_limits.yaml`:
- Maximum position sizes
- Daily loss limits
- Portfolio Greeks thresholds

## Testing
Run the comprehensive test suite:
```bash
# Test individual components
python test_greeks_engine.py
python test_risk_engine.py
python test_execution_engine.py
python test_signal_generation.py

# Run all tests
python -m pytest
```

## Development

### Code Quality
- **Type hints**: Full mypy support
- **Formatting**: Black code formatter
- **Linting**: Comprehensive error checking

### Dependencies
- **Core**: numpy, pandas, scipy for numerical computing
- **Options**: py_vollib, mibian for Greeks calculations
- **Risk**: arch, statsmodels for statistical analysis
- **Execution**: alpaca-py, ccxt for broker integration

## Performance
- **Real-time processing**: Sub-second latency for market data
- **Scalability**: Horizontal scaling support
- **Optimization**: Vectorized calculations and efficient data structures

## Security
- **API key management**: Secure environment variable handling
- **Database security**: Encrypted connections and user isolation
- **Risk controls**: Automated position limits and circuit breakers

## Monitoring
- **Real-time alerts**: Slack integration for critical events
- **Performance metrics**: Prometheus metrics collection
- **Logging**: Structured logging with correlation IDs

## Contributing
1. Fork the repository
2. Create a feature branch
3. Add tests for new functionality
4. Ensure all tests pass
5. Submit a pull request

## License
[Add your license information here]

## Support
For questions and support, please open an issue in the repository.
