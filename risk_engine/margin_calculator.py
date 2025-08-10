from typing import Dict, Tuple, List
import structlog

logger = structlog.get_logger()

class MarginCalculator:
    """
    Calculate margin requirements for options positions
    Uses CBOE margin rules
    """
    
    def __init__(self, account_equity: float):
        self.account_equity = account_equity
        self.maintenance_margin = 0.0
        self.initial_margin = 0.0
        
    def calculate_option_margin(self, 
                              position_type: str,
                              option_type: str,
                              quantity: int,
                              spot: float,
                              strike: float,
                              option_price: float) -> Tuple[float, float]:
        """
        Calculate initial and maintenance margin
        Returns (initial_margin, maintenance_margin)
        """
        
        contracts = abs(quantity)
        multiplier = 100  # Standard option multiplier
        
        if position_type == "LONG":
            # Long options - pay full premium
            margin = contracts * option_price * multiplier
            return (margin, 0)  # No maintenance margin for long options
            
        elif position_type == "SHORT":
            if option_type == "C":  # Short call
                return self._short_call_margin(contracts, spot, strike, option_price)
            else:  # Short put
                return self._short_put_margin(contracts, spot, strike, option_price)
        
        elif position_type == "SPREAD":
            # Spread margin is max loss
            return self._spread_margin(quantity, spot, strike)
            
        return (0, 0)
        
    def _short_call_margin(self, contracts: int, spot: float, 
                          strike: float, premium: float) -> Tuple[float, float]:
        """Calculate margin for short calls"""
        
        multiplier = 100
        
        # CBOE formula for uncovered calls
        # 100% of premium + greater of:
        # 1) 20% of underlying - OTM amount
        # 2) 10% of underlying
        
        otm_amount = max(0, strike - spot)
        
        margin1 = 0.20 * spot - otm_amount
        margin2 = 0.10 * spot
        
        base_margin = max(margin1, margin2) * contracts * multiplier
        premium_credit = premium * contracts * multiplier
        
        initial_margin = base_margin - premium_credit  # Net margin
        maintenance_margin = base_margin * 0.75  # 75% of initial
        
        return (max(0, initial_margin), max(0, maintenance_margin))
        
    def _short_put_margin(self, contracts: int, spot: float, 
                         strike: float, premium: float) -> Tuple[float, float]:
        """Calculate margin for short puts"""
        
        multiplier = 100
        
        # CBOE formula for uncovered puts
        # 100% of premium + greater of:
        # 1) 20% of underlying - OTM amount
        # 2) 10% of strike price
        
        otm_amount = max(0, spot - strike)
        
        margin1 = 0.20 * spot - otm_amount
        margin2 = 0.10 * strike
        
        base_margin = max(margin1, margin2) * contracts * multiplier
        premium_credit = premium * contracts * multiplier
        
        initial_margin = base_margin - premium_credit
        maintenance_margin = base_margin * 0.75
        
        return (max(0, initial_margin), max(0, maintenance_margin))
        
    def _spread_margin(self, quantity: int, long_strike: float, 
                      short_strike: float) -> Tuple[float, float]:
        """Calculate margin for spreads"""
        
        # For credit spreads, margin is the width of strikes
        spread_width = abs(long_strike - short_strike)
        margin = spread_width * abs(quantity) * 100
        
        return (margin, margin)  # Same for initial and maintenance
        
    def calculate_portfolio_margin(self, positions: List[Dict]) -> Dict:
        """Calculate total portfolio margin requirements"""
        
        total_initial = 0.0
        total_maintenance = 0.0
        margin_by_symbol = {}
        
        for position in positions:
            initial, maintenance = self.calculate_option_margin(
                position_type=position['type'],
                option_type=position['option_type'],
                quantity=position['quantity'],
                spot=position['spot'],
                strike=position['strike'],
                option_price=position['price']
            )
            
            total_initial += initial
            total_maintenance += maintenance
            
            symbol = position['symbol']
            if symbol not in margin_by_symbol:
                margin_by_symbol[symbol] = {'initial': 0, 'maintenance': 0}
                
            margin_by_symbol[symbol]['initial'] += initial
            margin_by_symbol[symbol]['maintenance'] += maintenance
            
        # Calculate margin utilization
        margin_usage = total_initial / self.account_equity if self.account_equity > 0 else 0
        excess_liquidity = self.account_equity - total_initial
        
        return {
            'total_initial_margin': total_initial,
            'total_maintenance_margin': total_maintenance,
            'margin_by_symbol': margin_by_symbol,
            'margin_usage': margin_usage,
            'excess_liquidity': excess_liquidity,
            'margin_call': excess_liquidity < total_maintenance,
            'can_trade': margin_usage < 0.5  # 50% limit
        }
