from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
import asyncio
import structlog

from .order_manager import OrderType, OrderStatus

logger = structlog.get_logger()

class SmartOrderRouter:
    """
    Intelligent order routing and price improvement
    Handles limit order placement and dynamic repricing
    """
    
    def __init__(self, order_manager, market_data_feed):
        self.order_manager = order_manager
        self.market_data = market_data_feed
        self.working_orders = {}
        self.price_improvement_stats = {
            'attempts': 0,
            'improvements': 0,
            'total_saved': 0.0
        }
        
    async def route_order(self, order) -> None:
        """Route order with smart execution logic"""
        
        logger.info("Routing order",
                   order_id=order.order_id,
                   symbol=order.symbol,
                   side=order.side)
                   
        # Determine routing strategy
        if order.order_type == OrderType.MARKET:
            await self._route_market_order(order)
        elif order.order_type == OrderType.LIMIT:
            await self._route_limit_order(order)
            
    async def _route_limit_order(self, order) -> None:
        """Smart limit order routing with price improvement"""
        
        self.working_orders[order.order_id] = {
            'order': order,
            'start_time': datetime.now(),
            'reprice_count': 0,
            'last_quote': None
        }
        
        # Start order working logic
        asyncio.create_task(self._work_limit_order(order))
        
    async def _work_limit_order(self, order) -> None:
        """Work limit order to get best fill"""
        
        max_work_time = 300  # 5 minutes max
        reprice_interval = 30  # Check every 30 seconds
        start_time = datetime.now()
        
        while order.order_id in self.working_orders:
            # Check if order is filled
            if order.status in [OrderStatus.FILLED, OrderStatus.CANCELLED]:
                del self.working_orders[order.order_id]
                break
                
            # Check timeout
            if (datetime.now() - start_time).seconds > max_work_time:
                logger.warning("Order timeout, converting to market",
                             order_id=order.order_id)
                await self._convert_to_market(order)
                break
                
            # Get current quote
            quote = await self._get_current_quote(order)
            if not quote:
                await asyncio.sleep(5)
                continue
                
            # Determine if we should reprice
            should_reprice, new_price = self._calculate_reprice(order, quote)
            
            if should_reprice and new_price:
                self.order_manager.update_order_price(order.order_id, new_price)
                self.working_orders[order.order_id]['reprice_count'] += 1
                self.price_improvement_stats['attempts'] += 1
                
            # Wait before next check
            await asyncio.sleep(reprice_interval)
            
    def _calculate_reprice(self, order, quote: Dict) -> Tuple[bool, Optional[float]]:
        """Calculate if and how to reprice order"""
        
        bid = quote['bid']
        ask = quote['ask']
        mid = (bid + ask) / 2
        spread = ask - bid
        
        working_data = self.working_orders[order.order_id]
        
        # Different logic for buy vs sell
        if order.side == 'BUY':
            # For buying, we want lower prices
            if order.limit_price > ask:
                # We're paying more than ask, reprice to mid
                return True, mid
                
            elif order.limit_price < bid:
                # We're below bid, might need to walk up
                if working_data['reprice_count'] < 3:
                    # Walk up slowly
                    new_price = order.limit_price + (spread * 0.25)
                    return True, min(new_price, mid)
                    
        else:  # SELL
            # For selling, we want higher prices
            if order.limit_price < bid:
                # We're selling below bid, reprice to mid
                return True, mid
                
            elif order.limit_price > ask:
                # We're above ask, might need to walk down
                if working_data['reprice_count'] < 3:
                    # Walk down slowly
                    new_price = order.limit_price - (spread * 0.25)
                    return True, max(new_price, mid)
                    
        # Check if spread is tightening
        if working_data['last_quote']:
            old_spread = working_data['last_quote']['ask'] - working_data['last_quote']['bid']
            if spread < old_spread * 0.8:  # Spread tightened 20%
                # Reprice to new mid
                return True, mid
                
        working_data['last_quote'] = quote
        return False, None
        
    async def _get_current_quote(self, order) -> Optional[Dict]:
        """Get current market quote for order"""
        
        # In production, this would query real-time data
        # For now, simulate
        import random
        
        base_bid = 10.0
        base_ask = 10.20
        
        # Add some randomness
        bid = base_bid + random.uniform(-0.10, 0.10)
        ask = base_ask + random.uniform(-0.10, 0.10)
        
        return {
            'bid': round(bid, 2),
            'ask': round(ask, 2),
            'last': round((bid + ask) / 2, 2),
            'volume': random.randint(100, 1000)
        }
        
    async def _convert_to_market(self, order) -> None:
        """Convert limit order to market for immediate fill"""
        
        order.order_type = OrderType.MARKET
        order.limit_price = None
        
        logger.info("Converting to market order",
                   order_id=order.order_id)
                   
        # In production, this would modify the order at broker
        # For now, simulate immediate fill
        await self._simulate_market_fill(order)
        
    async def _simulate_market_fill(self, order) -> None:
        """Simulate market order fill"""
        
        quote = await self._get_current_quote(order)
        
        # Market orders fill at slightly worse price
        if order.side == 'BUY':
            fill_price = quote['ask'] + 0.01
        else:
            fill_price = quote['bid'] - 0.01
            
        fill_data = {
            'quantity': order.quantity,
            'price': fill_price,
            'commission': 0.65  # Per contract
        }
        
        self.order_manager.process_fill(order.order_id, fill_data)
        
    def get_execution_stats(self) -> Dict:
        """Get execution performance statistics"""
        
        total_orders = self.price_improvement_stats['attempts']
        
        if total_orders == 0:
            improvement_rate = 0
            avg_improvement = 0
        else:
            improvement_rate = self.price_improvement_stats['improvements'] / total_orders
            avg_improvement = self.price_improvement_stats['total_saved'] / total_orders
            
        return {
            'working_orders': len(self.working_orders),
            'price_improvement_rate': improvement_rate,
            'average_improvement': avg_improvement,
            'total_saved': self.price_improvement_stats['total_saved']
        }
