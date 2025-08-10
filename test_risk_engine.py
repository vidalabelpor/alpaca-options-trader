#!/usr/bin/env python3
"""
Test the Risk Engine - Your Trading Guardian

This demonstrates how the risk engine protects your capital by enforcing
hard limits on all trading decisions.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import redis
import json
from datetime import datetime, timedelta

from risk_engine.risk_limits import RiskLimitsManager
from risk_engine.position_monitor import PositionMonitor
from risk_engine.margin_calculator import MarginCalculator

def test_risk_engine():
    """Test the risk management system"""
    
    print("=== Testing Risk Engine ===\n")
    
    # Initialize components
    redis_client = redis.Redis(host='localhost', port=6379, db=0)
    risk_limits = RiskLimitsManager()
    position_monitor = PositionMonitor(redis_client, risk_limits)
    margin_calc = MarginCalculator(account_equity=10000.0)
    
    # Test 1: Risk limit checks
    print("Test 1: Risk Limit Validation")
    
    # Check position size limit
    can_trade = risk_limits.check_position_limit(
        position_size=15,  # Too large
        current_positions=5
    )
    print(f"Can open 15 contracts: {can_trade}")
    print(f"Violations: {risk_limits.get_violations()}\n")
    
    # Test 2: Margin calculation
    print("Test 2: Margin Requirements")
    
    # Short put margin
    initial, maintenance = margin_calc.calculate_option_margin(
        position_type="SHORT",
        option_type="P",
        quantity=-5,
        spot=450.0,
        strike=445.0,
        option_price=3.50
    )
    print(f"Short 5 puts: Initial=${initial:,.0f}, Maintenance=${maintenance:,.0f}\n")
    
    # Test 3: Position monitoring
    print("Test 3: Position Monitoring")
    
    # Add test position
    position_data = {
        'symbol': 'SPY',
        'expiration': datetime.now() + timedelta(days=30),
        'strike': 450.0,
        'option_type': 'C',
        'quantity': 10,
        'entry_price': 8.50,
        'current_price': 7.20,  # Losing position
        'greeks': {
            'delta': 0.45,
            'gamma': 0.015,
            'theta': -0.25,
            'vega': 0.50
        }
    }
    
    result = position_monitor.update_position("SPY_450C_0130", position_data)
    print(f"Position update: {result}\n")
    
    # Test 4: Portfolio metrics
    print("Test 4: Portfolio Risk Metrics")
    
    metrics = position_monitor.calculate_portfolio_metrics()
    print(f"Portfolio metrics: {json.dumps(metrics, indent=2)}\n")
    
    # Test 5: Check if we can trade
    print("Test 5: Pre-trade Risk Checks")
    
    # Simulate a new trade
    new_position_margin = margin_calc.calculate_option_margin(
        position_type="SHORT",
        option_type="C",
        quantity=-10,
        spot=450.0,
        strike=460.0,
        option_price=2.50
    )
    
    portfolio_margin = margin_calc.calculate_portfolio_margin([
        {
            'symbol': 'SPY',
            'type': 'SHORT',
            'option_type': 'C',
            'quantity': -10,
            'spot': 450.0,
            'strike': 460.0,
            'price': 2.50
        }
    ])
    
    print(f"Portfolio margin status: {json.dumps(portfolio_margin, indent=2)}\n")
    
    # Check all risk gates
    can_open_position = all([
        risk_limits.check_position_limit(10, 1),
        risk_limits.check_margin_requirement(
            portfolio_margin['total_initial_margin'],
            10000.0,
            portfolio_margin['excess_liquidity']
        ),
        portfolio_margin['can_trade']
    ])
    
    print(f"Can open new position: {can_open_position}")
    
    print("\n=== Risk Engine Test Complete ===")

if __name__ == "__main__":
    test_risk_engine()
