from typing import Dict, List, Optional
from datetime import datetime
import redis
import json
import structlog
from concurrent.futures import ThreadPoolExecutor
import asyncio

logger = structlog.get_logger()

class SignalGenerator:
    """
    Main signal generation orchestrator
    Combines all analysis to generate actionable trading signals
    """
    
    def __init__(self, redis_client: redis.Redis, 
                 vol_analyzer, option_screener, risk_limits):
        self.redis = redis_client
        self.vol_analyzer = vol_analyzer
        self.screener = option_screener
        self.risk_limits = risk_limits
        self.active_signals = {}
        
    async def scan_for_opportunities(self, symbols: List[str]) -> List[Dict]:
        """Scan multiple symbols for trading opportunities"""
        
        all_signals = []
        
        # Check if trading is halted
        halt_status = self.redis.get("trading:halt")
        if halt_status:
            halt_data = json.loads(halt_status)
            if halt_data.get('halted'):
                logger.warning("Trading halted, no new signals", 
                             reason=halt_data.get('reason'))
                return []
        
        # Process symbols concurrently
        with ThreadPoolExecutor(max_workers=5) as executor:
            futures = []
            
            for symbol in symbols:
                future = executor.submit(
                    self._analyze_symbol, symbol
                )
                futures.append((symbol, future))
                
            for symbol, future in futures:
                try:
                    signals = future.result(timeout=10)
                    all_signals.extend(signals)
                except Exception as e:
                    logger.error("Failed to analyze symbol", 
                               symbol=symbol, error=str(e))
                    
        # Rank and filter signals
        ranked_signals = self._rank_signals(all_signals)
        
        # Store top signals
        self._store_signals(ranked_signals[:10])
        
        return ranked_signals[:10]
        
    def _analyze_symbol(self, symbol: str) -> List[Dict]:
        """Analyze single symbol for opportunities"""
        
        signals = []
        
        # Get current options chain from Redis
        options_chain = self._get_options_chain(symbol)
        if not options_chain:
            return signals
            
        # Get price history (would come from data pipeline)
        # For now, simulate with random data
        import pandas as pd
        import numpy as np
        
        dates = pd.date_range(end=datetime.now(), periods=252)
        prices = pd.Series(
            np.random.randn(252).cumsum() + 450,
            index=dates
        )
        
        # Calculate volatility metrics
        realized_vol = self.vol_analyzer.calculate_realized_volatility(prices)
        
        # Simulate IV series
        iv_series = pd.Series(
            np.random.uniform(0.15, 0.35, 252),
            index=dates
        )
        
        vol_metrics = self.vol_analyzer.calculate_volatility_metrics(
            spot=prices.iloc[-1],
            iv_series=iv_series,
            realized_vol=realized_vol
        )
        
        # Detect volatility events
        events = self.vol_analyzer.detect_volatility_events(vol_metrics)
        
        # Find specific opportunities based on events
        if "VOL_CRUSH_SETUP" in events:
            # Look for premium selling
            sell_signals = self.screener.find_premium_selling_opportunities(
                symbol, options_chain, vol_metrics
            )
            signals.extend(sell_signals)
            
        if "VOL_EXPANSION_SETUP" in events:
            # Look for long volatility plays
            # Implementation would go here
            pass
            
        # Always check for arbitrage
        arb_signals = self.screener.find_volatility_arbitrage(
            symbol, options_chain, vol_metrics
        )
        signals.extend(arb_signals)
        
        # Add metadata to all signals
        for signal in signals:
            signal['generated_at'] = datetime.now().isoformat()
            signal['volatility_metrics'] = vol_metrics
            signal['events'] = events
            
        return signals
        
    def _get_options_chain(self, symbol: str) -> List[Dict]:
        """Get options chain from Redis"""
        
        options = []
        
        # Get all options for symbol
        pattern = f"quote:{symbol}:*"
        keys = self.redis.keys(pattern)
        
        for key in keys[:50]:  # Limit to prevent overload
            try:
                quote_data = self.redis.get(key)
                if quote_data:
                    quote = json.loads(quote_data)
                    
                    # Parse key for contract details
                    parts = key.decode().split(':')
                    
                    option_data = {
                        'symbol': symbol,
                        'expiration': datetime.strptime(parts[2], '%Y%m%d'),
                        'strike': float(parts[3]),
                        'option_type': parts[4],
                        'bid': float(quote['bid']),
                        'ask': float(quote['ask']),
                        'volume': quote.get('volume', 0),
                        'open_interest': quote.get('open_interest', 0),
                        'implied_volatility': float(quote.get('iv', 0.20)),
                        'underlying_price': float(quote.get('underlying', 450))
                    }
                    
                    options.append(option_data)
                    
            except Exception as e:
                logger.debug("Failed to parse option", key=key, error=str(e))
                
        return options
        
    def _rank_signals(self, signals: List[Dict]) -> List[Dict]:
        """Rank signals by expected value and risk"""
        
        for signal in signals:
            # Calculate expected value
            # This is simplified - in production use Kelly criterion
            
            if signal['strategy'] == 'SELL_PREMIUM':
                # Expected value = Premium * Win% - Loss * Loss%
                premium = signal['option']['ask']
                win_prob = 0.70  # From score
                loss = signal['option']['strike'] - signal['option']['underlying_price']
                loss_prob = 1 - win_prob
                
                signal['expected_value'] = (premium * win_prob) - (abs(loss) * loss_prob)
                signal['risk_reward'] = premium / abs(loss) if loss != 0 else 0
                
            elif signal['strategy'] == 'CALENDAR_SPREAD':
                # Expected value based on IV differential
                signal['expected_value'] = signal['iv_differential'] * 100
                signal['risk_reward'] = signal['iv_differential'] / 0.05  # Risk threshold
                
            # Adjust for current portfolio exposure
            signal['portfolio_fit_score'] = self._calculate_portfolio_fit(signal)
            
            # Combined ranking score
            signal['rank_score'] = (
                signal['score'] * 0.4 +
                signal['expected_value'] * 0.3 +
                signal['portfolio_fit_score'] * 0.3
            )
            
        # Sort by rank score
        signals.sort(key=lambda x: x['rank_score'], reverse=True)
        
        return signals
        
    def _calculate_portfolio_fit(self, signal: Dict) -> float:
        """Score how well signal fits current portfolio"""
        
        # Get current portfolio metrics
        metrics_data = self.redis.hget("portfolio:metrics", "current")
        if not metrics_data:
            return 50.0  # Neutral if no portfolio
            
        metrics = json.loads(metrics_data)
        
        score = 50.0  # Base score
        
        # Penalize if adding to already high exposure
        if signal['strategy'] == 'SELL_PREMIUM':
            if metrics['total_theta'] < -300:  # Already high theta
                score -= 20
                
        # Reward if signal reduces portfolio risk
        if signal.get('greeks'):
            signal_delta = signal['greeks']['delta'] * 100  # 1 contract
            
            # If signal reduces absolute delta, reward
            if abs(metrics['total_delta'] + signal_delta) < abs(metrics['total_delta']):
                score += 20
                
        return score
        
    def _store_signals(self, signals: List[Dict]) -> None:
        """Store signals in Redis for execution"""
        
        # Clear old signals
        self.redis.delete("signals:active")
        
        # Store new signals
        for i, signal in enumerate(signals):
            signal_id = f"signal_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{i}"
            
            self.redis.hset(
                "signals:active",
                signal_id,
                json.dumps(signal, default=str)  # Handle datetime serialization
            )
            
            # Set expiration on signal (30 minutes)
            self.redis.expire(f"signals:active:{signal_id}", 1800)
            
        logger.info("Signals generated", count=len(signals))
