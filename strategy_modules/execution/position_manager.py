from typing import Dict, List, Optional
from datetime import datetime, timedelta
import redis
import json
import structlog

from .order_manager import Order, OrderType

logger = structlog.get_logger()

class PositionManager:
    """
    Manages open positions lifecycle
    Handles exits, adjustments, and rolling
    """
    
    def __init__(self, redis_client: redis.Redis, 
                 order_manager, greeks_engine):
        self.redis = redis_client
        self.order_manager = order_manager
        self.greeks_engine = greeks_engine
        self.positions = {}
        
    def load_positions(self) -> None:
        """Load all open positions from Redis"""
        positions_data = self.redis.hgetall("positions:open")
        for position_id, position_json in positions_data.items():
            position = json.loads(position_json)
            self.positions[position_id.decode()] = position
        logger.info("Positions loaded", count=len(self.positions))
        
    def check_exit_conditions(self) -> List[Dict]:
        """Check all positions for exit conditions"""
        exit_signals = []
        for position_id, position in self.positions.items():
            # Get current market data
            current_price = self._get_current_price(position)
            if not current_price:
                continue
                
            # Calculate P&L
            entry_value = position['quantity'] * position['entry_price'] * 100
            current_value = position['quantity'] * current_price * 100
            pnl = current_value - entry_value
            pnl_percent = pnl / abs(entry_value)
            
            # Check various exit conditions
            exit_reason = None
            
            # 1. Profit target (50% of max profit for short options)
            if position['quantity'] < 0:  # Short position
                max_profit = abs(entry_value)
                if pnl >= max_profit * 0.5:
                    exit_reason = "PROFIT_TARGET_50"
                    
            # 2. Stop loss (200% loss)
            if pnl_percent < -2.0:
                exit_reason = "STOP_LOSS_200"
                
            # 3. Time-based exit (< 7 DTE)
            expiration = datetime.fromisoformat(position['option_details']['expiration'])
            days_to_expiry = (expiration - datetime.now()).days
            if days_to_expiry <= 7:
                exit_reason = "EXPIRATION_APPROACHING"
                
            # 4. Delta threshold
            greeks = self._calculate_current_greeks(position)
            if greeks and abs(greeks['delta']) > 0.70:
                exit_reason = "DELTA_THRESHOLD"
                
            # 5. Volatility regime change
            if self._check_volatility_change(position):
                exit_reason = "VOLATILITY_REGIME_CHANGE"
                
            if exit_reason:
                exit_signals.append({
                    'position_id': position_id,
                    'position': position,
                    'reason': exit_reason,
                    'current_price': current_price,
                    'pnl': pnl,
                    'pnl_percent': pnl_percent,
                    'days_to_expiry': days_to_expiry,
                    'action': 'CLOSE'
                })
                
        return exit_signals
        
    def check_adjustment_opportunities(self) -> List[Dict]:
        """Check for position adjustment opportunities"""
        adjustments = []
        for position_id, position in self.positions.items():
            # Only check short premium positions
            if position['quantity'] >= 0:
                continue
                
            current_price = self._get_current_price(position)
            if not current_price:
                continue
                
            greeks = self._calculate_current_greeks(position)
            if not greeks:
                continue
                
            # Check for rolling opportunities
            expiration = datetime.fromisoformat(position['option_details']['expiration'])
            days_to_expiry = (expiration - datetime.now()).days
            
            # 1. Roll for duration (21 DTE roll to 45 DTE)
            if 15 <= days_to_expiry <= 21:
                adjustments.append({
                    'position_id': position_id,
                    'position': position,
                    'reason': 'ROLL_DURATION',
                    'action': 'ROLL_OUT',
                    'target_dte': 45
                })
                
            # 2. Roll for strike (if tested)
            spot_price = self._get_spot_price(position['symbol'])
            if spot_price:
                strike = position['option_details']['strike']
                if position['option_details']['option_type'] == 'P':  # Put being tested
                    if spot_price < strike * 1.05:  # Within 5% of strike
                        adjustments.append({
                            'position_id': position_id,
                            'position': position,
                            'reason': 'STRIKE_TESTED',
                            'action': 'ROLL_DOWN',
                            'current_spot': spot_price
                        })
                        
        return adjustments
        
    def execute_exit(self, exit_signal: Dict) -> bool:
        """Execute position exit"""
        position = exit_signal['position']
        
        # Create closing order (opposite of position)
        close_quantity = -position['quantity']  # Flip sign
        
        order = Order(
            symbol=position['symbol'],
            quantity=close_quantity,
            order_type=OrderType.LIMIT,
            side='BUY' if close_quantity > 0 else 'SELL',
            option_details=position['option_details'],
            limit_price=exit_signal['current_price']
        )
        
        order.metadata = {
            'action': 'CLOSE',
            'position_id': exit_signal['position_id'],
            'exit_reason': exit_signal['reason'],
            'pnl': exit_signal['pnl']
        }
        
        # Submit order
        if self.order_manager.submit_order(order):
            logger.info("Exit order submitted", 
                       position_id=exit_signal['position_id'],
                       reason=exit_signal['reason'],
                       pnl=exit_signal['pnl'])
            return True
        return False
        
    def execute_roll(self, adjustment: Dict) -> bool:
        """Execute position roll"""
        position = adjustment['position']
        
        if adjustment['action'] == 'ROLL_OUT':
            # Roll to later expiration, same strike
            new_expiration = self._find_target_expiration(
                position['symbol'], 
                adjustment['target_dte']
            )
            if not new_expiration:
                return False
                
            # Create spread order (close current, open new)
            # In production, this would be a single spread order
            
            # Close current
            close_order = Order(
                symbol=position['symbol'],
                quantity=-position['quantity'],
                order_type=OrderType.LIMIT,
                side='BUY' if position['quantity'] < 0 else 'SELL',
                option_details=position['option_details']
            )
            
            # Open new
            new_option_details = position['option_details'].copy()
            new_option_details['expiration'] = new_expiration.isoformat()
            
            open_order = Order(
                symbol=position['symbol'],
                quantity=position['quantity'],
                order_type=OrderType.LIMIT,
                side='SELL' if position['quantity'] < 0 else 'BUY',
                option_details=new_option_details
            )
            
            # Submit both orders
            # In production, use a spread order for atomic execution
            
            logger.info("Roll orders created", 
                       position_id=adjustment['position_id'],
                       action=adjustment['action'])
            return True
            
        return False
        
    def _get_current_price(self, position: Dict) -> Optional[float]:
        """Get current market price for position"""
        # Query Redis for latest quote
        strike = position['option_details']['strike']
        exp_date = position['option_details']['expiration'][:10].replace('-', '')
        opt_type = position['option_details']['option_type']
        
        key = f"quote:{position['symbol']}:{exp_date}:{strike}:{opt_type}"
        quote_data = self.redis.get(key)
        
        if quote_data:
            quote = json.loads(quote_data)
            return (float(quote['bid']) + float(quote['ask'])) / 2
            
        return None
        
    def _calculate_current_greeks(self, position: Dict) -> Optional[Dict]:
        """Calculate current Greeks for position"""
        # In production, get real market data
        # For now, return sample Greeks
        return {
            'delta': 0.45,
            'gamma': 0.02,
            'theta': -0.15,
            'vega': 0.35
        }
        
    def _check_volatility_change(self, position: Dict) -> bool:
        """Check if volatility regime has changed significantly"""
        # Compare entry IV to current IV
        # In production, implement proper vol regime detection
        return False
        
    def _get_spot_price(self, symbol: str) -> Optional[float]:
        """Get current spot price for underlying"""
        # In production, get from data feed
        return 450.0  # Placeholder
        
    def _find_target_expiration(self, symbol: str, target_dte: int) -> Optional[datetime]:
        """Find expiration date closest to target DTE"""
        # In production, query available expirations
        # For now, return a date ~45 days out
        return datetime.now() + timedelta(days=target_dte)
