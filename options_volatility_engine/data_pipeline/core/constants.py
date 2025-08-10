from enum import Enum
from decimal import Decimal

class OptionType(Enum):
    CALL = 'C'
    PUT = 'P'

class MarketState(Enum):
    PREMARKET = 'premarket'
    REGULAR = 'regular'
    AFTERHOURS = 'afterhours'
    CLOSED = 'closed'

# Data validation thresholds
MAX_VALID_IV = Decimal('5.0')  # 500% IV is garbage data
MIN_VALID_IV = Decimal('0.01')  # 1% IV minimum
MAX_SPREAD_PERCENTAGE = Decimal('0.10')  # 10% bid-ask spread max
MIN_VOLUME_THRESHOLD = 10  # Ignore quotes with volume < 10
STALE_QUOTE_SECONDS = 300  # 5 minutes
