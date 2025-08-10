from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
from decimal import Decimal
from enum import Enum
import uuid
import structlog
import redis
import json

logger = structlog.get_logger()

class OrderStatus(Enum):
    PENDING = "PENDING"
    SUBMITTED = "SUBMITTED"
    PARTIAL = "PARTIAL"
    FILLED = "FILLED"
    CANCELLED = "CANCELLED"
    REJECTED = "REJECTED"
    EXPIRED = "EXPIRED"

class OrderType(Enum):
    MARKET = "MARKET"
    LIMIT = "LIMIT"
    STOP = "STOP"
    STOP_LIMIT = "STOP_LIMIT"

class Order:
    """Order data structure"""
    def __init__(self, 
                 symbol: str,
                 quantity: int,
                 order_type: OrderType,
                 side: str,  # BUY or SELL
                 option_details: Dict = None,
                 limit_price: float = None,
                 stop_price: float = None):
        
        self.order_id = str(uuid.uuid4())
        self.symbol = symbol
        self.quantity = quantity
        self.order_type = order_type
        self.side = side
        self.option_details = option_details  # strike, expiry, type
        self.limit_price = limit_price
        self.stop_price = stop_price
        self.status = OrderStatus.PENDING
        self.created_at = datetime.now()
        self.filled_quantity = 0
        self.average_fill_price = 0.0
        self.fills = []
        self.signal_id = None
        self.metadata = {}
        
    def to_dict(self) -> Dict:
        """Convert to dictionary for storage"""
        return {
            'order_id': self.order_id,
            'symbol': self.symbol,
            'quantity': self.quantity,
            'order_type': self.order_type.value,
            'side': self.side,
            'option_details': self.option_details,
            'limit_price': self.limit_price,
            'stop_price': self.stop_price,
            'status': self.status.value,
            'created_at': self.created_at.isoformat(),
            'filled_quantity': self.filled_quantity,
            'average_fill_price': self.average_fill_price,
            'fills': self.fills,
            'signal_id': self.signal_id,
            'metadata': self.metadata
        }

class OrderManager:
    """
    Manages order lifecycle from creation to fill
    Handles smart order routing and execution logic
    """
    
    def __init__(self, redis_client: redis.Redis, risk_engine):
        self.redis = redis_client
        self.risk_engine = risk_engine
        self.active_orders = {}
        self.order_history = []
        self.execution_stats = {
            'total_orders': 0,
            'filled_orders': 0,
            'rejected_orders': 0,
            'total_slippage': 0.0,
            'positive_slippage': 0.0,
            'negative_slippage': 0.0
        }
        
    def create_order_from_signal(self, signal: Dict) -> Optional[Order]:
        """Create order from trading signal"""
        
        if signal['strategy'] == 'SELL_PREMIUM':
            return self._create_premium_selling_order(signal)
        elif signal['strategy'] == 'CALENDAR_SPREAD':
            return self._create_calendar_spread_orders(signal)
        else:
            logger.warning("Unknown strategy type", strategy=signal['strategy'])
            return None
            
    def _create_premium_selling_order(self, signal: Dict) -> Order:
        """Create order for premium selling strategy"""
        
        option = signal['option']
        
        # Determine position size based on risk
        position_size = self._calculate_position_size(signal)
        
        # Smart limit pricing - start at mid, walk to market
        bid = option['bid']
        ask = option['ask']
        mid = (bid + ask) / 2
        
        # For selling, start slightly above mid
        limit_price = mid + (ask - mid) * 0.25
        
        order = Order(
            symbol=signal['symbol'],
            quantity=-position_size,  # Negative for selling
            order_type=OrderType.LIMIT,
            side='SELL',
            option_details={
                'strike': option['strike'],
                'expiration': option['expiration'].isoformat(),
                'option_type': option['option_type']
            },
            limit_price=round(limit_price, 2)
        )
        
        order.signal_id = signal.get('signal_id')
        order.metadata = {
            'strategy': 'SELL_PREMIUM',
            'target_fill': mid,
            'walk_limit': bid,  # Walk down to bid if needed
            'iv': option['implied_volatility'],
            'score': signal['score']
        }
        
        return order
        
    def _calculate_position_size(self, signal: Dict) -> int:
        """Calculate position size based on Kelly criterion and risk limits"""
        
        # Get account equity
        account_data = self.redis.get("account:equity")
        if not account_data:
            logger.error("No account data found")
            return 1
            
        equity = float(json.loads(account_data))
        
        # Kelly formula: f = (p*b - q) / b
        # Where p = win prob, q = loss prob, b = win/loss ratio
        
        if signal['strategy'] == 'SELL_PREMIUM':
            win_prob = signal['score'] / 100  # Convert score to probability
            loss_prob = 1 - win_prob
            
            premium = signal['option']['ask']
            max_loss = abs(signal['option']['strike'] - signal['option']['underlying_price'])
            win_loss_ratio = premium / max_loss if max_loss > 0 else 0
            
            kelly_fraction = (win_prob * win_loss_ratio - loss_prob) / win_loss_ratio
            kelly_fraction = max(0, min(0.25, kelly_fraction))  # Cap at 25%
            
            # Position size in contracts
            risk_per_contract = max_loss * 100  # 100 shares per contract
            position_size = int((equity * kelly_fraction) / risk_per_contract)
            
            # Apply risk limits
            max_contracts = min(
                position_size,
                10,  # Max position size limit
                int(equity * 0.05 / premium / 100)  # Max 5% of equity in premium
            )
            
            return max(1, max_contracts)
            
        return 1  # Default to 1 contract
        
    def submit_order(self, order: Order) -> bool:
        """Submit order after risk checks"""
        
        # Risk check
        if not self.risk_engine.approve_order(order):
            order.status = OrderStatus.REJECTED
            logger.warning("Order rejected by risk engine", order_id=order.order_id)
            return False
            
        # Store order
        order.status = OrderStatus.SUBMITTED
        self.active_orders[order.order_id] = order
        
        # Store in Redis
        self.redis.hset(
            "orders:active",
            order.order_id,
            json.dumps(order.to_dict())
        )
        
        # Update stats
        self.execution_stats['total_orders'] += 1
        
        logger.info("Order submitted",
                   order_id=order.order_id,
                   symbol=order.symbol,
                   quantity=order.quantity,
                   limit=order.limit_price)
                   
        return True
        
    def update_order_price(self, order_id: str, new_limit: float) -> bool:
        """Update limit price for working order"""
        
        if order_id not in self.active_orders:
            return False
            
        order = self.active_orders[order_id]
        
        if order.status != OrderStatus.SUBMITTED:
            return False
            
        old_limit = order.limit_price
        order.limit_price = new_limit
        
        # Update in Redis
        self.redis.hset(
            "orders:active",
            order.order_id,
            json.dumps(order.to_dict())
        )
        
        logger.info("Order repriced",
                   order_id=order_id,
                   old_limit=old_limit,
                   new_limit=new_limit)
                   
        return True
        
    def process_fill(self, order_id: str, fill_data: Dict) -> None:
        """Process order fill"""
        
        if order_id not in self.active_orders:
            logger.error("Fill for unknown order", order_id=order_id)
            return
            
        order = self.active_orders[order_id]
        
        # Record fill
        fill = {
            'timestamp': datetime.now().isoformat(),
            'quantity': fill_data['quantity'],
            'price': fill_data['price'],
            'commission': fill_data.get('commission', 0)
        }
        
        order.fills.append(fill)
        order.filled_quantity += fill_data['quantity']
        
        # Update average fill price
        total_value = sum(f['quantity'] * f['price'] for f in order.fills)
        total_quantity = sum(f['quantity'] for f in order.fills)
        order.average_fill_price = total_value / total_quantity if total_quantity > 0 else 0
        
        # Update status
        if abs(order.filled_quantity) >= abs(order.quantity):
            order.status = OrderStatus.FILLED
            self._process_filled_order(order)
        else:
            order.status = OrderStatus.PARTIAL
            
        # Update Redis
        self.redis.hset(
            "orders:active",
            order.order_id,
            json.dumps(order.to_dict())
        )
        
        # Calculate slippage
        if order.metadata.get('target_fill'):
            slippage = order.average_fill_price - order.metadata['target_fill']
            
            # For sell orders, negative slippage is good
            if order.side == 'SELL':
                slippage = -slippage
                
            self.execution_stats['total_slippage'] += slippage
            
            if slippage > 0:
                self.execution_stats['positive_slippage'] += slippage
            else:
                self.execution_stats['negative_slippage'] += abs(slippage)
                
        logger.info("Order fill processed",
                   order_id=order_id,
                   filled=order.filled_quantity,
                   total=order.quantity,
                   avg_price=order.average_fill_price)
                   
    def _process_filled_order(self, order: Order) -> None:
        """Handle fully filled order"""
        
        # Move to history
        self.order_history.append(order)
        del self.active_orders[order.order_id]
        
        # Remove from active orders in Redis
        self.redis.hdel("orders:active", order.order_id)
        
        # Store in history
        self.redis.hset(
            "orders:history",
            order.order_id,
            json.dumps(order.to_dict())
        )
        
        # Update stats
        self.execution_stats['filled_orders'] += 1
        
        # Create position entry
        self._create_position(order)
        
    def _create_position(self, order: Order) -> None:
        """Create position from filled order"""
        
        position = {
            'symbol': order.symbol,
            'option_details': order.option_details,
            'quantity': order.filled_quantity,
            'entry_price': order.average_fill_price,
            'entry_date': datetime.now().isoformat(),
            'order_id': order.order_id,
            'signal_id': order.signal_id,
            'metadata': order.metadata
        }
        
        position_id = f"{order.symbol}_{order.option_details['strike']}_{order.option_details['option_type']}"
        
        self.redis.hset(
            "positions:open",
            position_id,
            json.dumps(position)
        )
        
        logger.info("Position created from order",
                   position_id=position_id,
                   quantity=position['quantity'],
                   entry=position['entry_price'])
