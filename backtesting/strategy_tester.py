from typing import Dict, List
import pandas as pd
import numpy as np
from datetime import datetime
import structlog

logger = structlog.get_logger()

class VolatilityPremiumStrategy:
    """
    Backtest implementation of volatility premium selling strategy
    """
    
    def __init__(self, parameters: Dict = None):
        self.params = parameters or {}
        # Set default parameters
        self.params.setdefault('min_iv_rank', 70)  # Minimum IV percentile
        self.params.setdefault('min_premium', 1.00)  # Minimum premium to collect
        self.params.setdefault('max_dte', 45)
        self.params.setdefault('min_dte', 15)
        self.params.setdefault('profit_target', 0.50)  # Take profit at 50%
        self.params.setdefault('stop_loss', 2.00)  # Stop at 200% loss
        self.params.setdefault('delta_threshold', 0.30)  # Max delta for entry
        self.current_date = None  # Will be set by backtest engine
        
    def generate_signals(self, market_data: pd.DataFrame) -> List[Dict]:
        """Generate entry signals based on high IV"""
        
        signals = []
        
        # Filter for options meeting criteria
        for idx, row in market_data.iterrows():
            # Check DTE
            current_date = self.current_date or datetime.now()
            dte = (row['expiration'] - current_date).days
            if not (self.params['min_dte'] <= dte <= self.params['max_dte']):
                continue
                
            # Check IV rank
            if row.get('iv_rank', 0) < self.params['min_iv_rank']:
                continue
                
            # Check premium
            if row['bid'] < self.params['min_premium']:
                continue
                
            # Check delta
            if abs(row.get('delta', 0)) > self.params['delta_threshold']:
                continue
                
            # Create signal
            signal = {
                'timestamp': self.current_date or datetime.now(),
                'symbol': row['symbol'],
                'strategy': 'SELL_PREMIUM',
                'option': {
                    'strike': row['strike'],
                    'expiration': row['expiration'],
                    'option_type': row['option_type'],
                    'bid': row['bid'],
                    'ask': row['ask'],
                    'implied_volatility': row['implied_volatility'],
                    'underlying_price': row['underlying_price'],
                    'delta': row.get('delta', 0.20)
                },
                'score': self._score_opportunity(row)
            }
            
            signals.append(signal)
            
        # Return top opportunities
        signals.sort(key=lambda x: x['score'], reverse=True)
        
        # Debug logging
        logger.info(f"Generated {len(signals)} signals from {len(market_data)} options")
        if signals:
            logger.info(f"Top signal score: {signals[0]['score']:.2f}")
            
        return signals[:3]
        
    def check_exits(self, 
                   positions: Dict,
                   market_data: pd.DataFrame) -> List[Dict]:
        """Check for exit conditions"""
        
        exit_signals = []
        
        for position_id, position in positions.items():
            # Get current option data
            option_data = self._find_option_data(position, market_data)
            
            if not option_data:
                continue
                
            # Calculate current P&L
            current_price = (option_data['bid'] + option_data['ask']) / 2
            entry_price = position['entry_price']
            
            if position['quantity'] < 0:  # Short position
                pnl_pct = (entry_price - current_price) / entry_price
            else:
                pnl_pct = (current_price - entry_price) / entry_price
                
            # Check profit target
            if pnl_pct >= self.params['profit_target']:
                exit_signals.append({
                    'position_id': position_id,
                    'position': position,
                    'reason': 'PROFIT_TARGET',
                    'current_price': current_price
                })
                continue
                
            # Check stop loss
            if pnl_pct <= -self.params['stop_loss']:
                exit_signals.append({
                    'position_id': position_id,
                    'position': position,
                    'reason': 'STOP_LOSS',
                    'current_price': current_price
                })
                continue
                
                    # Check DTE
        current_date = self.current_date or datetime.now()
        dte = (position['expiration'] - current_date).days
        if dte <= 7:
            exit_signals.append({
                'position_id': position_id,
                'position': position,
                'reason': 'EXPIRATION_NEAR',
                'current_price': current_price
            })
                
        return exit_signals
        
    def _score_opportunity(self, option_data: pd.Series) -> float:
        """Score the opportunity (0-100)"""
        
        score = 0.0
        
        # IV rank component
        iv_rank = option_data.get('iv_rank', 50)
        score += (iv_rank / 100) * 40
        
        # Premium component
        premium = option_data['bid']
        score += min(30, premium * 10)
        
        # Liquidity component
        spread = option_data['ask'] - option_data['bid']
        spread_pct = spread / option_data['ask'] if option_data['ask'] > 0 else 1
        score += max(0, 30 - spread_pct * 100)
        
        return score
        
    def _find_option_data(self, 
                         position: Dict,
                         market_data: pd.DataFrame) -> pd.Series:
        """Find option data in market data"""
        
        # Match by strike, expiration, type
        mask = (
            (market_data['strike'] == position['strike']) &
            (market_data['expiration'] == position['expiration']) &
            (market_data['option_type'] == position['option_type'])
        )
        
        matches = market_data[mask]
        
        if not matches.empty:
            return matches.iloc[0]
            
        return None
