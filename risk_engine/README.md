# Risk Engine - Your Trading Guardian 🛡️

> **"When your strategy says buy and risk says no, risk wins. Always."**

The Risk Engine is the critical component that separates successful traders from those who become cautionary tales. It has **veto power** over ALL trading decisions and protects your capital with multiple layers of risk management.

## 🚨 Why This Matters

- **Capital Preservation**: Prevents catastrophic losses that can wipe out your account
- **Emotional Discipline**: Removes human emotion from risk decisions
- **Regulatory Compliance**: Ensures you stay within exchange and broker limits
- **Professional Standards**: Implements institutional-grade risk management

## 🏗️ Architecture

### Core Components

1. **RiskLimits** - Hard limits that cannot be exceeded
2. **RiskLimitsManager** - Loads and enforces risk limits
3. **CoreRiskEngine** - Integrates with Greeks engine and enforces all checks

### Risk Categories

#### Position Limits
- Maximum position size per trade
- Maximum total portfolio positions
- Symbol concentration limits

#### Greek Limits
- Portfolio delta exposure
- Gamma risk management
- Vega sensitivity limits
- Theta decay protection

#### P&L Protection
- Daily loss limits
- Weekly loss limits
- Maximum drawdown protection

#### Margin Management
- Maximum margin usage
- Minimum excess liquidity requirements

#### Time Decay
- Maximum days to expiry
- Minimum days to expiry (no weeklies < 7 days)

#### Volatility Limits
- Maximum IV percentile for buying
- Minimum IV percentile for selling

## 🔧 Usage

### Basic Setup

```python
from risk_engine.risk_limits import RiskLimitsManager
from risk_engine.core_risk_engine import CoreRiskEngine

# Initialize risk engine
risk_manager = RiskLimitsManager("config/risk_limits.yaml")
risk_engine = CoreRiskEngine(risk_manager)
```

### Pre-Trade Risk Check

```python
# Before executing any trade
approved, warnings = risk_engine.pre_trade_risk_check(
    trade_params=trade_params,
    portfolio_greeks=portfolio_greeks,
    account_info=account_info
)

if not approved:
    logger.warning("Trade rejected by risk engine", warnings=warnings)
    return False
```

### Post-Trade Updates

```python
# After trade execution
risk_engine.post_trade_risk_update(trade_result)
```

### Emergency Functions

```python
# Emergency position closure
emergency_action = risk_engine.emergency_position_close(
    symbol="SPY_240315C500",
    reason="Margin call risk detected"
)
```

## 📊 Risk Dashboard

Get comprehensive risk metrics:

```python
dashboard = risk_engine.get_risk_dashboard()

print(f"Risk Score: {dashboard['risk_metrics']['risk_score']:.1f}")
print(f"Sharpe Ratio: {dashboard['risk_metrics']['sharpe_ratio']:.2f}")
print(f"Max Drawdown: {dashboard['risk_metrics']['max_drawdown']:.1%}")
print(f"VaR (95%): ${dashboard['risk_metrics']['var_95']:.0f}")
```

## ⚙️ Configuration

Edit `config/risk_limits.yaml` to customize your risk tolerance:

```yaml
limits:
  # Position limits
  max_position_size: 10
  max_portfolio_positions: 20
  max_symbol_concentration: 0.30
  
  # Greek limits
  max_portfolio_delta: 1000.0
  max_portfolio_gamma: 50.0
  max_portfolio_vega: 500.0
  max_negative_theta: -500.0
  
  # P&L limits
  max_daily_loss: 500.0
  max_weekly_loss: 1000.0
  max_drawdown: 0.20
  
  # Margin limits
  max_margin_usage: 0.50
  min_excess_liquidity: 2000.0
```

## 🧪 Testing

Run the comprehensive test suite:

```bash
python test_risk_engine.py
```

This will test:
- Risk limit enforcement
- Pre-trade risk checks
- Risk dashboard functionality
- Emergency functions

## 🔒 Integration Points

### With Greeks Engine
The risk engine integrates with your Greeks engine to:
- Check portfolio Greeks before trades
- Monitor delta, gamma, vega, and theta exposure
- Prevent excessive directional or volatility risk

### With Trading Engine
The risk engine provides:
- Pre-trade approval/rejection
- Post-trade risk updates
- Emergency position closure triggers

### With Portfolio Management
The risk engine tracks:
- Position counts and sizes
- P&L metrics and drawdowns
- Margin usage and liquidity

## 🚨 Risk Events

The engine logs all risk events:
- **TRADE_REJECTED** - When trades violate limits
- **EMERGENCY_CLOSE** - When positions must be closed immediately
- **LIMIT_VIOLATION** - When any risk limit is exceeded

## 📈 Risk Metrics

### Risk Score (0-100)
- **0-25**: Low risk
- **26-50**: Moderate risk
- **51-75**: High risk
- **76-100**: Critical risk

### Key Metrics
- **Sharpe Ratio**: Risk-adjusted returns
- **Maximum Drawdown**: Largest peak-to-trough decline
- **Value at Risk (VaR)**: Potential loss at 95% confidence
- **Position Concentration**: Risk from single positions

## 🎯 Best Practices

1. **Never Override Risk Decisions**: If risk says no, the trade doesn't happen
2. **Regular Monitoring**: Check risk dashboard daily
3. **Limit Adjustments**: Modify limits based on market conditions
4. **Emergency Procedures**: Have plans for when limits are exceeded
5. **Documentation**: Log all risk decisions and violations

## ⚠️ Warning Signs

Watch for these risk indicators:
- Risk score > 75
- Multiple limit violations
- Rapid drawdown increases
- Margin usage > 80%
- IV percentile extremes

## 🔄 Continuous Improvement

The risk engine evolves with:
- Market condition adjustments
- Performance analysis
- New risk factor identification
- Regulatory requirement updates

## 📚 Further Reading

- Options Risk Management
- Portfolio Greeks and Risk
- Value at Risk (VaR) Models
- Margin and Leverage Management
- Drawdown Protection Strategies

---

**Remember**: The risk engine is your guardian, not your enemy. It's the difference between surviving market volatility and becoming a statistic. Trust it, respect it, and let it protect your capital.
