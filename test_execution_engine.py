#!/usr/bin/env python3
"""
Test script for the execution engine
Demonstrates order creation, routing, and execution monitoring
"""

import asyncio
import redis
import json
from datetime import datetime

from strategy_modules.execution.order_manager import OrderManager, Order, OrderType
from strategy_modules.execution.smart_router import SmartOrderRouter
from strategy_modules.execution.position_manager import PositionManager
from strategy_modules.greeks.black_scholes_engine import BlackScholesEngine
from risk_engine.risk_limits import RiskLimitsManager

class MockRiskEngine:
    """Mock risk engine for testing"""
    def approve_order(self, order):
        return True  # Approve all orders for testing

async def test_execution():
    """Test execution engine"""
    
    print("=== Testing Execution Engine ===\n")
    
    # Initialize components
    redis_client = redis.Redis(host='localhost', port=6379, db=0)
    risk_engine = MockRiskEngine()
    order_manager = OrderManager(redis_client, risk_engine)
    router = SmartOrderRouter(order_manager, None)
    
    # Store test account equity
    redis_client.set("account:equity", json.dumps(10000.0))
    
    # Test 1: Create order from signal
    print("Test 1: Create Order from Signal")
    
    test_signal = {
        'signal_id': 'test_001',
        'symbol': 'SPY',
        'strategy': 'SELL_PREMIUM',
        'score': 85,
        'option': {
            'strike': 445.0,
            'expiration': datetime(2024, 2, 16),
            'option_type': 'P',
            'bid': 3.20,
            'ask': 3.40,
            'implied_volatility': 0.22,
            'underlying_price': 450.0
        }
    }
    
    order = order_manager.create_order_from_signal(test_signal)
    print(f"Created order: {json.dumps(order.to_dict(), indent=2, default=str)}\n")
    
    # Test 2: Submit order
    print("Test 2: Submit Order")
    
    success = order_manager.submit_order(order)
    print(f"Order submitted: {success}")
    print(f"Order status: {order.status.value}\n")
    
    # Test 3: Smart routing
    print("Test 3: Smart Order Routing")
    
    await router.route_order(order)
    
    # Wait a bit for routing to work
    await asyncio.sleep(2)
    
    # Check working orders
    stats = router.get_execution_stats()
    print(f"Routing stats: {json.dumps(stats, indent=2)}\n")
    
    # Test 4: Simulate fill
    print("Test 4: Process Order Fill")
    
    fill_data = {
        'quantity': -5,  # Filled 5 contracts
        'price': 3.35,   # Filled at better price than mid
        'commission': 3.25
    }
    
    order_manager.process_fill(order.order_id, fill_data)
    
    # Check order status
    filled_order = order_manager.active_orders.get(order.order_id)
    if filled_order:
        print(f"Order still active: {filled_order.status.value}")
    else:
        print("Order completed and moved to history")
        
    # Check execution stats
    print(f"\nExecution stats: {json.dumps(order_manager.execution_stats, indent=2)}\n")
    
    # Test 5: Position management
    print("Test 5: Position Management")
    
    # Initialize position manager
    bs_engine = BlackScholesEngine()
    position_manager = PositionManager(redis_client, order_manager, bs_engine)
    
    # Load positions
    position_manager.load_positions()
    print(f"Open positions: {len(position_manager.positions)}")
    
    # Check exit conditions
    exit_signals = position_manager.check_exit_conditions()
    print(f"Exit signals: {len(exit_signals)}")
    
    if exit_signals:
        print(f"First exit signal: {json.dumps(exit_signals[0], indent=2, default=str)}")
        
    # Check for adjustments
    adjustments = position_manager.check_adjustment_opportunities()
    print(f"Adjustment opportunities: {len(adjustments)}\n")
    
    # Test 6: Check stored data
    print("Test 6: Verify Redis Storage")
    
    # Check active orders
    active_orders = redis_client.hgetall("orders:active")
    print(f"Active orders in Redis: {len(active_orders)}")
    
    # Check positions
    open_positions = redis_client.hgetall("positions:open")
    print(f"Open positions in Redis: {len(open_positions)}")
    
    if open_positions:
        # Display first position
        pos_id, pos_data = list(open_positions.items())[0]
        position = json.loads(pos_data)
        print(f"\nSample position: {pos_id.decode()}")
        print(f"  Symbol: {position['symbol']}")
        print(f"  Strike: {position['option_details']['strike']}")
        print(f"  Quantity: {position['quantity']}")
        print(f"  Entry: ${position['entry_price']}")
        
    print("\n=== Execution Engine Test Complete ===")

if __name__ == "__main__":
    asyncio.run(test_execution())
