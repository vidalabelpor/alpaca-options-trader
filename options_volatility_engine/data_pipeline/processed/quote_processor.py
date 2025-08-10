import asyncio
from typing import Dict, List, Optional
from datetime import datetime, timezone, timedelta
from decimal import Decimal
import structlog
import redis
import json

from ..core.data_structures import OptionsQuote
from ..core.constants import STALE_QUOTE_SECONDS, MIN_VALID_IV, MAX_VALID_IV

logger = structlog.get_logger()

class QuoteProcessor:
    """Process and validate raw quotes"""
    
    def __init__(self, redis_client: redis.Redis):
        self.redis = redis_client
        self.processed_count = 0
        self.rejected_count = 0
        self._quote_history: Dict[str, List[OptionsQuote]] = {}
        
    async def process_quote(self, quote: OptionsQuote) -> Optional[OptionsQuote]:
        """Full validation and enrichment pipeline"""
        
        # Step 1: Validation
        if not self._validate_quote(quote):
            self.rejected_count += 1
            return None
            
        # Step 2: Outlier detection
        if self._is_outlier(quote):
            logger.warning("Outlier detected", quote=quote)
            self.rejected_count += 1
            return None
            
        # Step 3: Cache in Redis
        await self._cache_quote(quote)
        
        # Step 4: Track history
        self._update_history(quote)
        
        self.processed_count += 1
        return quote
        
    def _validate_quote(self, quote: OptionsQuote) -> bool:
        """Comprehensive validation"""
        
        # Basic validation from data structure
        if not quote.is_valid():
            return False
            
        # IV validation
        if quote.implied_volatility:
            if quote.implied_volatility < MIN_VALID_IV:
                logger.debug("IV too low", iv=quote.implied_volatility)
                return False
            if quote.implied_volatility > MAX_VALID_IV:
                logger.debug("IV too high", iv=quote.implied_volatility)
                return False
                
        # Time validation - no future timestamps
        if quote.timestamp > datetime.now(timezone.utc):
            logger.error("Future timestamp detected", quote=quote)
            return False
            
        # Strike validation - must be reasonable
        if quote.underlying_price:
            strike_ratio = quote.strike / quote.underlying_price
            if strike_ratio < Decimal('0.5') or strike_ratio > Decimal('2.0'):
                logger.debug("Strike too far from underlying", 
                           strike=quote.strike, 
                           underlying=quote.underlying_price)
                return False
                
        return True
        
    def _is_outlier(self, quote: OptionsQuote) -> bool:
        """Detect statistical outliers"""
        
        key = f"{quote.symbol}:{quote.expiration}:{quote.strike}:{quote.option_type}"
        history = self._quote_history.get(key, [])
        
        if len(history) < 10:
            return False  # Not enough data
            
        # Check if current quote deviates significantly
        recent_mids = [q.mid_price for q in history[-10:]]
        avg_mid = sum(recent_mids) / len(recent_mids)
        
        deviation = abs(quote.mid_price - avg_mid) / avg_mid
        
        if deviation > Decimal('0.20'):  # 20% deviation
            return True
            
        return False
        
    async def _cache_quote(self, quote: OptionsQuote) -> None:
        """Store in Redis with TTL"""
        
        key = f"quote:{quote.symbol}:{quote.expiration.strftime('%Y%m%d')}:{quote.strike}:{quote.option_type}"
        
        quote_data = {
            'timestamp': quote.timestamp.isoformat(),
            'bid': str(quote.bid),
            'ask': str(quote.last),
            'last': str(quote.last) if quote.last else None,
            'volume': quote.volume,
            'open_interest': quote.open_interest,
            'iv': str(quote.implied_volatility) if quote.implied_volatility else None,
            'underlying': str(quote.underlying_price) if quote.underlying_price else None
        }
        
        # Store with 5 minute TTL
        self.redis.setex(key, 300, json.dumps(quote_data))
        
        # Also update sorted set for time series
        ts_key = f"quotes_ts:{quote.symbol}"
        self.redis.zadd(ts_key, {json.dumps(quote_data): quote.timestamp.timestamp()})
        
        # Trim old data (keep last hour)
        cutoff = (datetime.now(timezone.utc) - timedelta(hours=1)).timestamp()
        self.redis.zremrangebyscore(ts_key, 0, cutoff)
        
    def _update_history(self, quote: OptionsQuote) -> None:
        """Maintain rolling history for outlier detection"""
        
        key = f"{quote.symbol}:{quote.expiration}:{quote.strike}:{quote.option_type}"
        
        if key not in self._quote_history:
            self._quote_history[key] = []
            
        self._quote_history[key].append(quote)
        
        # Keep only last 100 quotes
        if len(self._quote_history[key]) > 100:
            self._quote_history[key] = self._quote_history[key][-100:]
            
    def get_stats(self) -> Dict:
        """Performance metrics"""
        return {
            'processed': self.processed_count,
            'rejected': self.rejected_count,
            'rejection_rate': self.rejected_count / (self.processed_count + self.rejected_count) if self.processed_count > 0 else 0,
            'cached_symbols': len(self._quote_history)
        }
