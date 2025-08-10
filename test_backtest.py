import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from backtesting.backtest_engine import BacktestEngine, BacktestConfig
from backtesting.strategy_tester import VolatilityPremiumStrategy
from backtesting.performance_analyzer import PerformanceAnalyzer

def generate_sample_data():
    """Generate sample options data for backtesting"""
    
    # Create date range
    start_date = datetime(2023, 1, 1)
    end_date = datetime(2024, 1, 1)
    dates = pd.date_range(start_date, end_date, freq='D')
    
    # Generate sample options chain
    data = []
    
    for date in dates:
        # Skip weekends
        if date.weekday() >= 5:
            continue
            
        # SPY underlying price with some randomness
        spy_price = 400 + np.sin(date.timetuple().tm_yday / 365 * 2 * np.pi) * 50
        spy_price += np.random.normal(0, 5)
        
        # Generate options for multiple expirations
        for days_ahead in [30, 45, 60]:
            expiration = date + timedelta(days=days_ahead)
            
            # Generate strikes around ATM
            for strike_offset in range(-10, 11, 5):
                strike = round(spy_price + strike_offset)
                
                # Calculate IV with some patterns
                base_iv = 0.15 + np.random.normal(0, 0.05)
                
                # Add IV spike events
                if date.month in [3, 9]:  # Simulate high vol periods
                    base_iv *= 1.5
                    
                # Calculate option prices (simplified Black-Scholes)
                for opt_type in ['C', 'P']:
                    # Simplified pricing
                    if opt_type == 'C':
                        intrinsic = max(0, spy_price - strike)
                    else:
                        intrinsic = max(0, strike - spy_price)
                        
                    time_value = base_iv * np.sqrt(days_ahead/365) * spy_price * 0.4
                    
                    theo_price = intrinsic + time_value
                    
                    # Add bid-ask spread
                    spread = 0.05 + 0.10 * (abs(strike - spy_price) / spy_price)
                    bid = theo_price * (1 - spread/2)
                    ask = theo_price * (1 + spread/2)
                    
                    # Calculate Greeks (simplified)
                    if opt_type == 'C':
                        delta = 0.5 + 0.5 * (spy_price - strike) / (spy_price * 0.1)
                        delta = max(0, min(1, delta))
                    else:
                        delta = -0.5 + 0.5 * (spy_price - strike) / (spy_price * 0.1)
                        delta = max(-1, min(0, delta))
                        
                    # Calculate IV rank
                    iv_rank = 50 + np.random.normal(0, 20)
                    if date.month in [3, 9]:
                        iv_rank = min(100, iv_rank + 30)
                        
                    data.append({
                        'date': date,
                        'symbol': 'SPY',
                        'underlying_price': spy_price,
                        'strike': strike,
                        'expiration': expiration,
                        'option_type': opt_type,
                        'bid': max(0.01, bid),
                        'ask': max(bid + 0.01, ask),
                        'implied_volatility': base_iv,
                        'delta': delta,
                        'volume': np.random.randint(10, 1000),
                        'open_interest': np.random.randint(100, 5000),
                        'iv_rank': iv_rank
                    })
                    
    # Convert to DataFrame
    df = pd.DataFrame(data)
    df.set_index('date', inplace=True)
    
    return df

def run_backtest():
    """Run complete backtest"""
    
    print("=== Running Strategy Backtest ===\n")
    
    # Generate sample data
    print("Generating sample market data...")
    market_data = generate_sample_data()
    print(f"Generated {len(market_data)} option quotes\n")
    
    # Configure backtest
    config = BacktestConfig(
        start_date=datetime(2023, 1, 1),
        end_date=datetime(2024, 1, 1),
        initial_capital=10000.0,
        commission_per_contract=0.65,
        slippage_pct=0.01,
        position_sizing="KELLY"
    )
    
    # Initialize strategy
    strategy = VolatilityPremiumStrategy({
        'min_iv_rank': 70,
        'min_premium': 1.00,
        'profit_target': 0.50,
        'stop_loss': 2.00
    })
    
    # Run backtest
    print("Running backtest...")
    engine = BacktestEngine(config)
    results = engine.run_backtest(strategy, market_data)
    
    # Display results
    print("\n=== Backtest Results ===")
    print(f"Total Return: {results.total_return:.2%}")
    print(f"Annualized Return: {results.annualized_return:.2%}")
    print(f"Sharpe Ratio: {results.sharpe_ratio:.2f}")
    print(f"Max Drawdown: {results.max_drawdown:.2%}")
    print(f"Win Rate: {results.win_rate:.2%}")
    print(f"Profit Factor: {results.profit_factor:.2f}")
    print(f"Total Trades: {results.total_trades}")
    print(f"Ending Capital: ${results.ending_capital:,.2f}")
    
    # Generate performance report
    print("\nGenerating performance report...")
    analyzer = PerformanceAnalyzer(results)
    analyzer.generate_report("backtest_report.html")
    
    # Display sample trades
    if results.trade_log:
        print("\n=== Sample Trades ===")
        for trade in results.trade_log[:5]:
            print(f"\nTrade ID: {trade['id']}")
            print(f"  Symbol: {trade['symbol']}")
            print(f"  Strike: ${trade['strike']}")
            print(f"  Type: {trade['option_type']}")
            print(f"  Quantity: {trade['quantity']}")
            print(f"  Entry: ${trade['entry_price']:.2f}")
            print(f"  Exit: ${trade.get('exit_price', 'N/A')}")
            print(f"  P&L: ${trade.get('pnl', 0):.2f}")
            print(f"  Exit Reason: {trade.get('exit_reason', 'Open')}")
            
    print("\n=== Backtest Complete ===")
    print("Check 'backtest_report.html' for detailed analysis")

if __name__ == "__main__":
    run_backtest()
