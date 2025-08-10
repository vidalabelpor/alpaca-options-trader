from decimal import Decimal
import numpy as np
from scipy.stats import norm
from datetime import datetime, timezone
from typing import Dict, Optional
import structlog

logger = structlog.get_logger()

class BlackScholesEngine:
    """
    Production-grade Greeks calculator
    Uses numpy for vectorized calculations
    """
    
    def __init__(self, risk_free_rate: float = 0.05):
        self.risk_free_rate = risk_free_rate
        self._cache = {}  # Short-lived cache for repeated calcs
        
    def calculate_all_greeks(self, 
                           spot: float,
                           strike: float,
                           time_to_expiry: float,
                           volatility: float,
                           option_type: str,
                           dividend_yield: float = 0.0) -> Dict[str, float]:
        """
        Calculate all Greeks in one pass
        More efficient than calling individual functions
        """
        
        # Validation
        if time_to_expiry <= 0:
            return self._expired_option_greeks(spot, strike, option_type)
            
        if volatility <= 0 or volatility > 5:  # 500% cap
            logger.warning("Invalid volatility", vol=volatility)
            return self._invalid_greeks()
            
        # Core calculations
        d1 = self._d1(spot, strike, time_to_expiry, volatility, dividend_yield)
        d2 = d1 - volatility * np.sqrt(time_to_expiry)
        
        # Pre-calculate common terms
        nd1 = norm.cdf(d1)
        nd2 = norm.cdf(d2)
        n_d1 = norm.pdf(d1)
        
        discount = np.exp(-self.risk_free_rate * time_to_expiry)
        div_discount = np.exp(-dividend_yield * time_to_expiry)
        
        # Greeks calculations
        if option_type.upper() == 'C':
            delta = div_discount * nd1
            price = (spot * div_discount * nd1 - 
                    strike * discount * nd2)
        else:  # Put
            delta = div_discount * (nd1 - 1)
            price = (strike * discount * (1 - nd2) - 
                    spot * div_discount * (1 - nd1))
            
        # Greeks that are same for calls and puts
        gamma = (div_discount * n_d1) / (spot * volatility * np.sqrt(time_to_expiry))
        vega = spot * div_discount * n_d1 * np.sqrt(time_to_expiry) / 100  # Per 1% vol
        theta = self._calculate_theta(spot, strike, time_to_expiry, volatility, 
                                     option_type, dividend_yield, n_d1, nd1, nd2) / 365  # Daily
        rho = self._calculate_rho(strike, time_to_expiry, option_type, 
                                  discount, nd2) / 100  # Per 1% rate
        
        return {
            'price': round(price, 4),
            'delta': round(delta, 4),
            'gamma': round(gamma, 5),
            'vega': round(vega, 4),
            'theta': round(theta, 4),
            'rho': round(rho, 4),
            'iv': round(volatility, 4)
        }
        
    def _d1(self, S: float, K: float, T: float, sigma: float, q: float) -> float:
        """Calculate d1 parameter"""
        return ((np.log(S / K) + (self.risk_free_rate - q + 0.5 * sigma**2) * T) /
                (sigma * np.sqrt(T)))
        
    def _calculate_theta(self, S: float, K: float, T: float, sigma: float,
                        option_type: str, q: float, n_d1: float, 
                        nd1: float, nd2: float) -> float:
        """Theta calculation"""
        
        first_term = -S * n_d1 * sigma * np.exp(-q * T) / (2 * np.sqrt(T))
        
        if option_type.upper() == 'C':
            second_term = q * S * nd1 * np.exp(-q * T)
            third_term = -self.risk_free_rate * K * np.exp(-self.risk_free_rate * T) * nd2
        else:
            second_term = -q * S * (1 - nd1) * np.exp(-q * T)
            third_term = self.risk_free_rate * K * np.exp(-self.risk_free_rate * T) * (1 - nd2)
            
        return first_term + second_term + third_term
        
    def _calculate_rho(self, K: float, T: float, option_type: str,
                      discount: float, nd2: float) -> float:
        """Rho calculation"""
        
        if option_type.upper() == 'C':
            return K * T * discount * nd2
        else:
            return -K * T * discount * (1 - nd2)
            
    def _expired_option_greeks(self, spot: float, strike: float, 
                              option_type: str) -> Dict[str, float]:
        """Greeks for expired options"""
        
        if option_type.upper() == 'C':
            price = max(0, spot - strike)
            delta = 1.0 if spot > strike else 0.0
        else:
            price = max(0, strike - spot)
            delta = -1.0 if spot < strike else 0.0
            
        return {
            'price': round(price, 4),
            'delta': round(delta, 4),
            'gamma': 0.0,
            'vega': 0.0,
            'theta': 0.0,
            'rho': 0.0,
            'iv': 0.0
        }
        
    def _invalid_greeks(self) -> Dict[str, float]:
        """Return structure for invalid inputs"""
        return {
            'price': 0.0,
            'delta': 0.0,
            'gamma': 0.0,
            'vega': 0.0,
            'theta': 0.0,
            'rho': 0.0,
            'iv': 0.0
        }
