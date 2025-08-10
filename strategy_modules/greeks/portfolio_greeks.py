from typing import Dict, List
from dataclasses import dataclass
from decimal import Decimal
import pandas as pd
import structlog

logger = structlog.get_logger()

@dataclass
class Position:
    """Single option position"""
    symbol: str
    expiration: str
    strike: float
    option_type: str
    quantity: int  # Positive for long, negative for short
    entry_price: float
    current_price: float
    
@dataclass
class PortfolioGreeks:
    """Aggregated portfolio Greeks"""
    total_delta: float
    total_gamma: float
    total_vega: float
    total_theta: float
    total_value: float
    delta_dollars: float  # Delta * underlying price
    gamma_dollars: float  # Gamma * underlying price^2 / 100

class PortfolioGreeksCalculator:
    """
    Calculate and monitor portfolio-wide Greeks
    Critical for risk management
    """
    
    def __init__(self, bs_engine):
        self.bs_engine = bs_engine
        self.positions: List[Position] = []
        
    def add_position(self, position: Position) -> None:
        """Add position to portfolio"""
        self.positions.append(position)
        logger.info("Position added", 
                   symbol=position.symbol,
                   strike=position.strike,
                   quantity=position.quantity)
        
    def calculate_portfolio_greeks(self, 
                                 market_data: Dict[str, Dict]) -> PortfolioGreeks:
        """
        Calculate aggregated Greeks for entire portfolio
        market_data format: {
            'SPY': {'spot': 450.5, 'rate': 0.05},
            'QQQ': {'spot': 380.2, 'rate': 0.05}
        }
        """
        
        total_delta = 0.0
        total_gamma = 0.0
        total_vega = 0.0
        total_theta = 0.0
        total_value = 0.0
        
        greeks_by_symbol = {}
        
        for position in self.positions:
            # Get market data for this symbol
            if position.symbol not in market_data:
                logger.error("No market data for position", 
                           symbol=position.symbol)
                continue
                
            spot = market_data[position.symbol]['spot']
            
            # Calculate time to expiry
            # In production, use actual calendar
            days_to_expiry = 30  # Placeholder
            time_to_expiry = days_to_expiry / 365.0
            
            # Get Greeks for this position
            greeks = self.bs_engine.calculate_all_greeks(
                spot=spot,
                strike=position.strike,
                time_to_expiry=time_to_expiry,
                volatility=0.20,  # Should come from IV solver
                option_type=position.option_type
            )
            
            # Scale by position size (remember 1 contract = 100 shares)
            position_multiplier = position.quantity * 100
            
            position_delta = greeks['delta'] * position_multiplier
            position_gamma = greeks['gamma'] * position_multiplier
            position_vega = greeks['vega'] * position_multiplier
            position_theta = greeks['theta'] * position_multiplier
            position_value = position.current_price * position_multiplier
            
            # Aggregate
            total_delta += position_delta
            total_gamma += position_gamma
            total_vega += position_vega
            total_theta += position_theta
            total_value += position_value
            
            # Track by symbol for risk limits
            if position.symbol not in greeks_by_symbol:
                greeks_by_symbol[position.symbol] = {
                    'delta': 0, 'gamma': 0, 'spot': spot
                }
            
            greeks_by_symbol[position.symbol]['delta'] += position_delta
            greeks_by_symbol[position.symbol]['gamma'] += position_gamma
            
        # Calculate dollar Greeks
        # For portfolio with multiple underlyings, this is approximate
        weighted_spot = sum(
            data['spot'] * abs(data['delta']) 
            for data in greeks_by_symbol.values()
        ) / (abs(total_delta) + 1e-10)
        
        delta_dollars = total_delta * weighted_spot
        gamma_dollars = total_gamma * (weighted_spot ** 2) / 100
        
        return PortfolioGreeks(
            total_delta=round(total_delta, 2),
            total_gamma=round(total_gamma, 4),
            total_vega=round(total_vega, 2),
            total_theta=round(total_theta, 2),
            total_value=round(total_value, 2),
            delta_dollars=round(delta_dollars, 2),
            gamma_dollars=round(gamma_dollars, 2)
        )
        
    def get_risk_report(self, portfolio_greeks: PortfolioGreeks) -> Dict:
        """Generate risk report with warnings"""
        
        warnings = []
        
        # Delta exposure checks
        if abs(portfolio_greeks.delta_dollars) > 10000:
            warnings.append(f"High delta exposure: ${portfolio_greeks.delta_dollars:,.0f}")
            
        # Gamma risk
        if abs(portfolio_greeks.gamma_dollars) > 1000:
            warnings.append(f"High gamma risk: ${portfolio_greeks.gamma_dollars:,.0f} per 1% move")
            
        # Theta bleed
        if portfolio_greeks.total_theta < -50:
            warnings.append(f"High theta decay: ${portfolio_greeks.total_theta:.0f} per day")
            
        # Vega exposure
        if abs(portfolio_greeks.total_vega) > 100:
            warnings.append(f"High vega exposure: ${portfolio_greeks.total_vega:.0f} per 1% IV")
            
        return {
            'portfolio_greeks': portfolio_greeks.__dict__,
            'warnings': warnings,
            'risk_score': len(warnings),  # Simple risk score
            'recommendation': self._get_hedge_recommendation(portfolio_greeks)
        }
        
    def _get_hedge_recommendation(self, greeks: PortfolioGreeks) -> str:
        """Suggest hedging action based on Greeks"""
        
        if abs(greeks.total_delta) > 100:
            direction = "puts" if greeks.total_delta > 0 else "calls"
            return f"Consider buying {direction} to reduce delta"
            
        if abs(greeks.total_gamma) > 10:
            return "Consider gamma hedging with ATM options"
            
        if greeks.total_theta < -100:
            return "Theta bleeding fast - consider closing some positions"
            
        return "Portfolio Greeks within acceptable range"
