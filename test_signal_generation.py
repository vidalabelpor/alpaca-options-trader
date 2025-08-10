import asyncio
import redis
import json
from datetime import datetime

from strategy_modules.signals.volatility_analyzer import VolatilityAnalyzer
from strategy_modules.signals.option_screener import OptionScreener
from strategy_modules.signals.signal_generator import SignalGenerator
from strategy_modules.greeks.black_scholes_engine import BlackScholesEngine
from risk_engine.risk_limits import RiskLimitsManager

async def test_signals():
    """Test signal generation system"""
    
    print("=== Testing Signal Generation ===\n")
    
    # Initialize components
    redis_client = redis.Redis(host='localhost', port=6379, db=0)
    vol_analyzer = VolatilityAnalyzer()
    bs_engine = BlackScholesEngine()
    screener = OptionScreener(vol_analyzer, bs_engine)
    risk_limits = RiskLimitsManager()
    
    signal_gen = SignalGenerator(
        redis_client, vol_analyzer, screener, risk_limits
    )
    
    # Test 1: Volatility analysis
    print("Test 1: Volatility Regime Detection")
    
    # Simulate some data
    import pandas as pd
    import numpy as np
    
    dates = pd.date_range(end=datetime.now(), periods=100)
    prices = pd.Series(450 + np.random.randn(100).cumsum(), index=dates)
    iv_series = pd.Series(0.20 + np.random.randn(100) * 0.05, index=dates)
    
    realized_vol = vol_analyzer.calculate_realized_volatility(prices)
    vol_metrics = vol_analyzer.calculate_volatility_metrics(
        spot=prices.iloc[-1],
        iv_series=iv_series,
        realized_vol=realized_vol
    )
    
    print(f"Volatility Metrics: {json.dumps(vol_metrics, indent=2)}\n")
    
    # Test 2: Event detection
    print("Test 2: Volatility Event Detection")
    
    # Force high volatility scenario
    vol_metrics['iv_percentile'] = 85
    vol_metrics['vol_momentum_5d'] = 0.25
    vol_metrics['iv_rv_ratio'] = 1.4
    
    events = vol_analyzer.detect_volatility_events(vol_metrics)
    print(f"Detected events: {events}\n")
    
    # Test 3: Signal generation
    print("Test 3: Generate Trading Signals")
    
    # Run signal scanner
    symbols = ['SPY', 'QQQ', 'IWM']
    signals = await signal_gen.scan_for_opportunities(symbols)
    
    print(f"Generated {len(signals)} signals\n")
    
    # Display top signals
    for i, signal in enumerate(signals[:3]):
        print(f"Signal {i+1}:")
        print(f"  Strategy: {signal.get('strategy')}")
        print(f"  Symbol: {signal.get('symbol')}")
        print(f"  Score: {signal.get('score', 0):.1f}")
        print(f"  Expected Value: ${signal.get('expected_value', 0):.2f}")
        print(f"  Rationale: {signal.get('rationale', 'N/A')}")
        print()
        
    # Test 4: Check Redis storage
    print("Test 4: Verify Signal Storage")
    
    active_signals = redis_client.hgetall("signals:active")
    print(f"Signals stored in Redis: {len(active_signals)}")
    
    if active_signals:
        # Get first signal
        signal_id, signal_data = list(active_signals.items())[0]
        signal = json.loads(signal_data)
        print(f"\nFirst stored signal: {signal_id.decode()}")
        print(f"Strategy: {signal.get('strategy')}")
        
    print("\n=== Signal Generation Test Complete ===")

if __name__ == "__main__":
    asyncio.run(test_signals())
