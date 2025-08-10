import numpy as np
from typing import Optional
import structlog

logger = structlog.get_logger()

class ImpliedVolatilitySolver:
    """
    Newton-Raphson solver for IV
    Faster and more stable than scipy's brentq
    """
    
    def __init__(self, bs_engine):
        self.bs_engine = bs_engine
        self.max_iterations = 50
        self.tolerance = 1e-6
        
    def solve_iv(self, 
                market_price: float,
                spot: float,
                strike: float,
                time_to_expiry: float,
                option_type: str,
                risk_free_rate: float = 0.05,
                dividend_yield: float = 0.0) -> Optional[float]:
        """
        Solve for implied volatility given market price
        Returns None if no solution found
        """
        
        # Quick sanity checks
        if market_price <= 0:
            return None
            
        # Intrinsic value check
        if option_type.upper() == 'C':
            intrinsic = max(0, spot - strike)
        else:
            intrinsic = max(0, strike - spot)
            
        if market_price < intrinsic:
            logger.warning("Market price below intrinsic", 
                         market_price=market_price, 
                         intrinsic=intrinsic)
            return None
            
        # Initial guess using Brenner-Subrahmanyam approximation
        initial_vol = self._initial_guess(market_price, spot, strike, 
                                         time_to_expiry, option_type)
        
        # Newton-Raphson iteration
        vol = initial_vol
        
        for i in range(self.max_iterations):
            # Calculate price and vega
            greeks = self.bs_engine.calculate_all_greeks(
                spot, strike, time_to_expiry, vol, 
                option_type, dividend_yield
            )
            
            bs_price = greeks['price']
            vega = greeks['vega'] * 100  # Convert back to per unit vol
            
            # Check convergence
            price_diff = market_price - bs_price
            if abs(price_diff) < self.tolerance:
                return vol
                
            # Vega too small, can't continue
            if abs(vega) < 1e-10:
                logger.debug("Vega too small", vol=vol, vega=vega)
                return None
                
            # Newton step with dampening
            vol_change = price_diff / vega
            
            # Limit step size to prevent overshooting
            vol_change = np.clip(vol_change, -0.5, 0.5)
            
            new_vol = vol + vol_change
            
            # Keep volatility in reasonable bounds
            new_vol = np.clip(new_vol, 0.01, 5.0)
            
            vol = new_vol
            
        logger.warning("IV solver did not converge", 
                      iterations=self.max_iterations,
                      last_vol=vol)
        return None
        
    def _initial_guess(self, market_price: float, spot: float, 
                      strike: float, time_to_expiry: float, 
                      option_type: str) -> float:
        """
        Brenner-Subrahmanyam approximation for initial IV guess
        """
        
        # At-the-money approximation
        if abs(spot - strike) < 0.01 * spot:  # Within 1% of ATM
            return (market_price / spot) * (2 * np.pi / time_to_expiry) ** 0.5
            
        # General approximation
        moneyness = spot / strike
        
        if option_type.upper() == 'C':
            if moneyness > 1.0:  # ITM call
                initial = 0.20 + 0.10 * (moneyness - 1.0)
            else:  # OTM call
                initial = 0.20 * moneyness
        else:  # Put
            if moneyness < 1.0:  # ITM put
                initial = 0.20 + 0.10 * (1.0 - moneyness)
            else:  # OTM put
                initial = 0.20 / moneyness
                
        return np.clip(initial, 0.05, 2.0)
