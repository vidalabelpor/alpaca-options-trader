import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta, timezone
import asyncio
import random
from decimal import Decimal
import structlog
from typing import Optional, AsyncGenerator

from ..core.data_structures import OptionsQuote
from ..core.constants import OptionType
from .base_feed import BaseDataFeed

logger = structlog.get_logger()

class DevelopmentFeed(BaseDataFeed):
    """Development feed using yfinance - NEVER use in production"""
    
    async def connect(self) -> None:
        self.is_connected = True
        logger.info("Development feed connected")
        
    async def disconnect(self) -> None:
        self.is_connected = False
        self._shutdown = True
        
    async def subscribe_options(self, symbols: list) -> None:
        self.symbols = symbols
        self.tickers = {symbol: yf.Ticker(symbol) for symbol in symbols}
        
    async def stream_quotes(self) -> AsyncGenerator[OptionsQuote, None]:
        """Simulate streaming quotes for development"""
        while not self._shutdown:
            for symbol in self.symbols:
                try:
                    ticker = self.tickers[symbol]
                    
                    # Get available expirations
                    expirations = ticker.options[:3]  # Next 3 expirations
                    
                    for exp_date in expirations:
                        chain = ticker.option_chain(exp_date)
                        
                        # Process calls
                        for _, call in chain.calls.iterrows():
                            quote = self._create_quote(
                                symbol, exp_date, call, 'C'
                            )
                            if quote and quote.is_valid():
                                yield quote
                                
                        # Process puts  
                        for _, put in chain.puts.iterrows():
                            quote = self._create_quote(
                                symbol, exp_date, put, 'P'
                            )
                            if quote and quote.is_valid():
                                yield quote
                                
                except Exception as e:
                    logger.error("Failed to fetch options data", 
                               symbol=symbol, error=str(e))
                    
            # Simulate real-time delay
            await asyncio.sleep(1)
            
    def _create_quote(self, symbol: str, exp_date: str, 
                     row: pd.Series, option_type: str) -> Optional[OptionsQuote]:
        """Convert yfinance data to OptionsQuote"""
        try:
            return OptionsQuote(
                symbol=symbol,
                expiration=datetime.strptime(exp_date, '%Y-%m-%d'),
                strike=Decimal(str(row['strike'])),
                option_type=option_type,
                timestamp=datetime.now(timezone.utc),
                bid=Decimal(str(row['bid'])),
                ask=Decimal(str(row['ask'])),
                last=Decimal(str(row['lastPrice'])),
                volume=int(row['volume']) if pd.notna(row['volume']) else 0,
                open_interest=int(row['openInterest']) if pd.notna(row['openInterest']) else 0,
                implied_volatility=Decimal(str(row['impliedVolatility'])) if pd.notna(row['impliedVolatility']) else None
            )
        except Exception as e:
            logger.debug("Failed to create quote", error=str(e))
            return None
