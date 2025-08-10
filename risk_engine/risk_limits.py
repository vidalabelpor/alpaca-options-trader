from dataclasses import dataclass
from typing import Dict, Optional
from decimal import Decimal
from datetime import datetime
import yaml
import structlog

logger = structlog.get_logger()

@dataclass
class RiskLimits:
    """Hard limits that cannot be exceeded"""
    # Position limits
    max_position_size: int = 10  # Max contracts per position
    max_portfolio_positions: int = 20  # Total open positions
    max_symbol_concentration: float = 0.30  # Max 30% in one symbol
    
    # Greek limits
    max_portfolio_delta: float = 1000.0  # Dollar delta
    max_portfolio_gamma: float = 50.0
    max_portfolio_vega: float = 500.0
    max_negative_theta: float = -500.0  # Max daily decay
    
    # P&L limits
    max_daily_loss: float = 500.0  # Daily stop loss
    max_weekly_loss: float = 1000.0
    max_drawdown: float = 0.20  # 20% from high water mark
    
    # Margin limits
    max_margin_usage: float = 0.50  # 50% of available margin
    min_excess_liquidity: float = 2000.0  # Cash buffer
    
    # Time limits
    max_days_to_expiry: int = 90
    min_days_to_expiry: int = 7  # No weeklies expiring < 7 days
    
    # Volatility limits
    max_iv_percentile: float = 80.0  # Don't buy above 80th percentile
    min_iv_percentile: float = 20.0  # Don't sell below 20th percentile

class RiskLimitsManager:
    """Load and enforce risk limits"""
    
    def __init__(self, config_path: str = "config/risk_limits.yaml"):
        self.limits = self._load_limits(config_path)
        self.violations = []
        
    def _load_limits(self, config_path: str) -> RiskLimits:
        """Load limits from config file"""
        try:
            with open(config_path, 'r') as f:
                config = yaml.safe_load(f)
                return RiskLimits(**config.get('limits', {}))
        except FileNotFoundError:
            logger.warning("Risk limits config not found, using defaults")
            return RiskLimits()
            
    def check_position_limit(self, position_size: int, 
                           current_positions: int) -> bool:
        """Check if new position violates limits"""
        
        if abs(position_size) > self.limits.max_position_size:
            self._add_violation(f"Position size {position_size} exceeds limit {self.limits.max_position_size}")
            return False
            
        if current_positions >= self.limits.max_portfolio_positions:
            self._add_violation(f"Portfolio has {current_positions} positions, limit is {self.limits.max_portfolio_positions}")
            return False
            
        return True
        
    def check_greek_limits(self, portfolio_greeks: Dict[str, float]) -> bool:
        """Check if Greeks are within limits"""
        
        violations = []
        
        if abs(portfolio_greeks.get('delta_dollars', 0)) > self.limits.max_portfolio_delta:
            violations.append(f"Delta ${portfolio_greeks['delta_dollars']:.0f} exceeds limit ${self.limits.max_portfolio_delta:.0f}")
            
        if abs(portfolio_greeks.get('gamma', 0)) > self.limits.max_portfolio_gamma:
            violations.append(f"Gamma {portfolio_greeks['gamma']:.2f} exceeds limit {self.limits.max_portfolio_gamma:.2f}")
            
        if portfolio_greeks.get('theta', 0) < self.limits.max_negative_theta:
            violations.append(f"Theta ${portfolio_greeks['theta']:.0f} exceeds decay limit ${self.limits.max_negative_theta:.0f}")
            
        if violations:
            for v in violations:
                self._add_violation(v)
            return False
            
        return True
        
    def check_margin_requirement(self, required_margin: float, 
                               available_margin: float,
                               excess_liquidity: float) -> bool:
        """Check if we have sufficient margin"""
        
        margin_usage = required_margin / available_margin if available_margin > 0 else 1.0
        
        if margin_usage > self.limits.max_margin_usage:
            self._add_violation(f"Margin usage {margin_usage:.1%} exceeds limit {self.limits.max_margin_usage:.1%}")
            return False
            
        if excess_liquidity < self.limits.min_excess_liquidity:
            self._add_violation(f"Excess liquidity ${excess_liquidity:.0f} below minimum ${self.limits.min_excess_liquidity:.0f}")
            return False
            
        return True
        
    def _add_violation(self, message: str) -> None:
        """Track violations for reporting"""
        self.violations.append({
            'timestamp': Decimal(str(datetime.now().timestamp())),
            'message': message
        })
        logger.warning("Risk limit violation", violation=message)
        
    def get_violations(self) -> list:
        """Get recent violations"""
        return self.violations[-10:]  # Last 10 violations
