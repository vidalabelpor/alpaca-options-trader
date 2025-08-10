from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Optional
from .constants import MAX_SPREAD_PERCENTAGE

@dataclass(frozen=True)
class OptionsQuote:
    """Immutable options quote - thread safe"""
    symbol: str
    expiration: datetime
    strike: Decimal
    option_type: str  # 'C' or 'P'
    timestamp: datetime
    bid: Decimal
    ask: Decimal
    last: Optional[Decimal] = None
    volume: int = 0
    open_interest: int = 0
    implied_volatility: Optional[Decimal] = None
    underlying_price: Optional[Decimal] = None
    
    @property
    def mid_price(self) -> Decimal:
        return (self.bid + self.ask) / 2
    
    @property
    def spread(self) -> Decimal:
        return self.ask - self.bid
    
    @property
    def spread_percentage(self) -> Optional[Decimal]:
        if self.mid_price > 0:
            return self.spread / self.mid_price
        return None
    
    def is_valid(self) -> bool:
        """Quick validation check"""
        if self.bid <= 0 or self.ask <= 0:
            return False
        if self.bid >= self.ask:
            return False
        if self.spread_percentage and self.spread_percentage > MAX_SPREAD_PERCENTAGE:
            return False
        return True
