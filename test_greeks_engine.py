import asyncio
from datetime import datetime, timedelta
import redis
import json

from strategy_modules.greeks.black_scholes_engine import BlackScholesEngine
from strategy_modules.greeks.iv_solver import ImpliedVolatilitySolver
from strategy_modules.greeks.portfolio_greeks import (
    PortfolioGreeksCalculator, Position
)

def test_greeks_engine():
    """Test the Greeks calculation engine"""
    
    print("=== Testing Greeks Engine ===\n")
    
    # Initialize engine
    bs_engine = BlackScholesEngine(risk_free_rate=0.05)
    iv_solver = ImpliedVolatilitySolver(bs_engine)
    
    # Test 1: Basic Greeks calculation
    print("Test 1: Calculate Greeks for ATM option")
    greeks = bs_engine.calculate_all_greeks(
        spot=450.0,
        strike=450.0,
        time_to_expiry=30/365,
        volatility=0.20,
        option_type='C'
    )
    print(f"ATM Call Greeks: {greeks}\n")
    
    # Test 2: IV solving
    print("Test 2: Solve for implied volatility")
    market_price = 8.50
    iv = iv_solver.solve_iv(
        market_price=market_price,
        spot=450.0,
        strike=450.0,
        time_to_expiry=30/365,
        option_type='C'
    )
    print(f"Market price ${market_price} implies IV of {iv:.1%}\n")
    
    # Test 3: Portfolio Greeks
    print("Test 3: Portfolio-wide Greeks calculation")
    
    portfolio_calc = PortfolioGreeksCalculator(bs_engine)
    
    # Add some positions
    positions = [
        Position('SPY', '2024-02-16', 450, 'C', 10, 8.50, 8.75),  # Long 10 calls
        Position('SPY', '2024-02-16', 445, 'P', -5, 6.20, 6.50),  # Short 5 puts
        Position('QQQ', '2024-02-16', 380, 'C', 5, 7.80, 8.10),   # Long 5 calls
    ]
    
    for pos in positions:
        portfolio_calc.add_position(pos)
    
    # Market data
    market_data = {
        'SPY': {'spot': 450.5, 'rate': 0.05},
        'QQQ': {'spot': 381.0, 'rate': 0.05}
    }
    
    # Calculate portfolio Greeks
    portfolio_greeks = portfolio_calc.calculate_portfolio_greeks(market_data)
    print(f"Portfolio Greeks: {portfolio_greeks}\n")
    
    # Get risk report
    risk_report = portfolio_calc.get_risk_report(portfolio_greeks)
    print("Risk Report:")
    print(f"  Warnings: {risk_report['warnings']}")
    print(f"  Risk Score: {risk_report['risk_score']}")
    print(f"  Recommendation: {risk_report['recommendation']}\n")
    
    # Test 4: Real-time monitoring with Redis data
    print("Test 4: Calculate Greeks from Redis quotes")
    
    redis_client = redis.Redis(host='localhost', port=6379, db=0)
    
    # Get a quote from Redis
    quote_keys = redis_client.keys("quote:SPY:*:*")
    if quote_keys:
        quote_data = redis_client.get(quote_keys[0])
        if quote_data:
            quote = json.loads(quote_data)
            print(f"Using Redis quote: {quote_keys[0].decode()}")
            
            # Extract data and calculate Greeks
            mid_price = (float(quote['bid']) + float(quote['ask'])) / 2
            
            # Solve for IV using market price
            iv = iv_solver.solve_iv(
                market_price=mid_price,
                spot=450.0,  # Would come from real-time feed
                strike=float(quote_keys[0].decode().split(':')[2]),
                time_to_expiry=30/365,  # Calculate from expiration
                option_type=quote_keys[0].decode().split(':')[3]
            )
            
            if iv:
                print(f"Implied volatility from market: {iv:.1%}")
    
    print("\n=== Greeks Engine Test Complete ===")

if __name__ == "__main__":
    test_greeks_engine()
