from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
import asyncio
import structlog
import json

from .order_manager import OrderManager, Order, OrderType, OrderStatus
from .smart_router import SmartOrderRouter
from .fill_monitor import FillMonitor

logger = structlog.get_logger()

class ExecutionEngine:
    """
    Main execution engine that orchestrates order execution
    Combines order management, smart routing, and fill monitoring
    """
    
    def __init__(self, redis_client, risk_engine, market_data_feed):
        self.redis = redis_client
        self.risk_engine = risk_engine
        self.market_data_feed = market_data_feed
        
        # Initialize components
        self.order_manager = OrderManager(redis_client, risk_engine)
        self.smart_router = SmartOrderRouter(self.order_manager, market_data_feed)
        self.fill_monitor = FillMonitor()
        
        # Execution state
        self.is_running = False
        self.execution_stats = {
            'orders_processed': 0,
            'orders_filled': 0,
            'orders_rejected': 0,
            'total_volume': 0,
            'start_time': None
        }
        
    async def start(self) -> None:
        """Start the execution engine"""
        
        self.is_running = True
        self.execution_stats['start_time'] = datetime.now().isoformat()
        
        logger.info("Execution engine started")
        
        # Start background tasks
        asyncio.create_task(self._monitor_orders())
        asyncio.create_task(self._process_signal_queue())
        
    async def stop(self) -> None:
        """Stop the execution engine"""
        
        self.is_running = False
        logger.info("Execution engine stopped")
        
        # Cancel all working orders
        await self._cancel_all_working_orders()
        
    async def execute_signal(self, signal: Dict) -> Dict:
        """Execute a trading signal through the execution engine"""
        
        logger.info("Executing signal",
                   signal_id=signal.get('signal_id'),
                   strategy=signal.get('strategy'),
                   symbol=signal.get('symbol'))
                   
        try:
            # Create order from signal
            order = self.order_manager.create_order_from_signal(signal)
            if not order:
                return {
                    'success': False,
                    'error': 'Failed to create order from signal',
                    'signal_id': signal.get('signal_id')
                }
                
            # Submit order
            if not self.order_manager.submit_order(order):
                return {
                    'success': False,
                    'error': 'Order rejected by risk engine',
                    'order_id': order.order_id,
                    'signal_id': signal.get('signal_id')
                }
                
            # Route order through smart router
            await self.smart_router.route_order(order)
            
            # Update stats
            self.execution_stats['orders_processed'] += 1
            
            return {
                'success': True,
                'order_id': order.order_id,
                'signal_id': signal.get('signal_id'),
                'status': order.status.value,
                'message': 'Order submitted and routed successfully'
            }
            
        except Exception as e:
            logger.error("Error executing signal",
                        signal_id=signal.get('signal_id'),
                        error=str(e))
            return {
                'success': False,
                'error': f'Execution error: {str(e)}',
                'signal_id': signal.get('signal_id')
            }
            
    async def _monitor_orders(self) -> None:
        """Background task to monitor order status and market conditions"""
        
        while self.is_running:
            try:
                # Check for orders that need attention
                await self._check_order_health()
                
                # Update market conditions
                await self._update_market_conditions()
                
                # Sleep before next check
                await asyncio.sleep(10)  # Check every 10 seconds
                
            except Exception as e:
                logger.error("Error in order monitoring", error=str(e))
                await asyncio.sleep(30)  # Wait longer on error
                
    async def _check_order_health(self) -> None:
        """Check health of working orders and take action if needed"""
        
        working_orders = self.smart_router.working_orders.copy()
        
        for order_id, working_data in working_orders.items():
            order = working_data['order']
            
            # Check if order has been working too long
            work_duration = (datetime.now() - working_data['start_time']).total_seconds()
            
            if work_duration > 600:  # 10 minutes
                logger.warning("Order working too long, considering cancellation",
                             order_id=order_id,
                             duration_minutes=work_duration/60)
                             
                # Check if we should cancel or convert to market
                if await self._should_cancel_order(order, working_data):
                    await self._cancel_order(order)
                    
            # Check if order needs price adjustment
            elif work_duration > 300:  # 5 minutes
                await self._check_price_adjustment(order)
                
    async def _should_cancel_order(self, order: Order, working_data: Dict) -> bool:
        """Determine if order should be cancelled"""
        
        # Check market conditions
        market_data = await self._get_market_data(order.symbol)
        if not market_data:
            return False
            
        # Check if market has moved significantly
        current_mid = (market_data['bid'] + market_data['ask']) / 2
        
        if order.side == 'BUY':
            # For buy orders, check if market moved up significantly
            if order.limit_price < current_mid * 0.95:  # 5% below current
                return True
        else:
            # For sell orders, check if market moved down significantly
            if order.limit_price > current_mid * 1.05:  # 5% above current
                return True
                
        return False
        
    async def _cancel_order(self, order: Order) -> None:
        """Cancel an order"""
        
        order.status = OrderStatus.CANCELLED
        
        # Remove from working orders
        if order.order_id in self.smart_router.working_orders:
            del self.smart_router.working_orders[order.order_id]
            
        # Update Redis
        self.redis.hdel("orders:active", order.order_id)
        
        logger.info("Order cancelled",
                   order_id=order.order_id,
                   symbol=order.symbol)
                   
    async def _check_price_adjustment(self, order: Order) -> None:
        """Check if order needs price adjustment"""
        
        market_data = await self._get_market_data(order.symbol)
        if not market_data:
            return
            
        # Get current quote
        current_bid = market_data['bid']
        current_ask = market_data['ask']
        current_mid = (current_bid + current_ask) / 2
        
        # Calculate if adjustment is needed
        if order.side == 'BUY':
            if order.limit_price < current_bid:
                # Order is below bid, might need to walk up
                new_price = min(current_mid, order.limit_price * 1.01)
                if new_price != order.limit_price:
                    self.order_manager.update_order_price(order.order_id, new_price)
        else:
            if order.limit_price > current_ask:
                # Order is above ask, might need to walk down
                new_price = max(current_mid, order.limit_price * 0.99)
                if new_price != order.limit_price:
                    self.order_manager.update_order_price(order.order_id, new_price)
                    
    async def _update_market_conditions(self) -> None:
        """Update market conditions for all active symbols"""
        
        active_symbols = set()
        
        # Get symbols from working orders
        for working_data in self.smart_router.working_orders.values():
            active_symbols.add(working_data['order'].symbol)
            
        # Get symbols from active orders
        for order in self.order_manager.active_orders.values():
            active_symbols.add(order.symbol)
            
        # Update market data for active symbols
        for symbol in active_symbols:
            market_data = await self._get_market_data(symbol)
            if market_data:
                # Store in Redis for other components
                self.redis.setex(
                    f"market_data:{symbol}:latest",
                    60,  # 1 minute TTL
                    json.dumps(market_data)
                )
                
    async def _get_market_data(self, symbol: str) -> Optional[Dict]:
        """Get current market data for symbol"""
        
        try:
            # This would integrate with real market data feed
            # For now, return simulated data
            return await self._simulate_market_data(symbol)
        except Exception as e:
            logger.error("Error getting market data", symbol=symbol, error=str(e))
            return None
            
    async def _simulate_market_data(self, symbol: str) -> Dict:
        """Simulate market data for testing"""
        
        import random
        
        # Base prices (would be real market data)
        base_price = 100.0 + random.uniform(-10, 10)
        spread_pct = random.uniform(0.1, 0.5)  # 0.1% to 0.5%
        
        bid = base_price * (1 - spread_pct/200)
        ask = base_price * (1 + spread_pct/200)
        
        return {
            'symbol': symbol,
            'bid': round(bid, 2),
            'ask': round(ask, 2),
            'last': round(base_price, 2),
            'volume': random.randint(1000, 10000),
            'timestamp': datetime.now().isoformat()
        }
        
    async def _process_signal_queue(self) -> None:
        """Background task to process signals from queue"""
        
        while self.is_running:
            try:
                # Check for new signals in Redis queue
                signal_data = self.redis.lpop("signals:queue")
                
                if signal_data:
                    signal = json.loads(signal_data)
                    await self.execute_signal(signal)
                else:
                    # No signals, wait a bit
                    await asyncio.sleep(5)
                    
            except Exception as e:
                logger.error("Error processing signal queue", error=str(e))
                await asyncio.sleep(10)
                
    async def _cancel_all_working_orders(self) -> None:
        """Cancel all working orders when stopping"""
        
        working_orders = list(self.smart_router.working_orders.keys())
        
        for order_id in working_orders:
            try:
                order = self.smart_router.working_orders[order_id]['order']
                await self._cancel_order(order)
            except Exception as e:
                logger.error("Error cancelling order", order_id=order_id, error=str(e))
                
    def get_execution_summary(self) -> Dict:
        """Get comprehensive execution summary"""
        
        # Get stats from all components
        order_stats = self.order_manager.execution_stats
        router_stats = self.smart_router.get_execution_stats()
        fill_stats = self.fill_monitor.get_execution_summary()
        
        return {
            'engine_stats': self.execution_stats,
            'order_stats': order_stats,
            'router_stats': router_stats,
            'fill_stats': fill_stats,
            'active_orders': len(self.order_manager.active_orders),
            'working_orders': len(self.smart_router.working_orders),
            'uptime': self._calculate_uptime()
        }
        
    def _calculate_uptime(self) -> Optional[str]:
        """Calculate engine uptime"""
        
        if not self.execution_stats['start_time']:
            return None
            
        start_time = datetime.fromisoformat(self.execution_stats['start_time'])
        uptime = datetime.now() - start_time
        
        # Format uptime
        days = uptime.days
        hours, remainder = divmod(uptime.seconds, 3600)
        minutes, seconds = divmod(remainder, 60)
        
        if days > 0:
            return f"{days}d {hours}h {minutes}m"
        elif hours > 0:
            return f"{hours}h {minutes}m"
        else:
            return f"{minutes}m {seconds}s"
            
    def get_performance_metrics(self) -> Dict:
        """Get detailed performance metrics"""
        
        # Calculate fill rate
        total_orders = self.execution_stats['orders_processed']
        filled_orders = self.execution_stats['orders_filled']
        fill_rate = (filled_orders / total_orders * 100) if total_orders > 0 else 0
        
        # Get slippage analysis
        slippage_alerts = self.fill_monitor.get_slippage_alerts()
        
        return {
            'fill_rate_pct': round(fill_rate, 2),
            'avg_fill_time_seconds': self.fill_monitor.execution_metrics['avg_fill_time'],
            'slippage_alerts': len(slippage_alerts),
            'high_slippage_alerts': len([a for a in slippage_alerts if a['severity'] == 'HIGH']),
            'execution_quality': self._assess_execution_quality()
        }
        
    def _assess_execution_quality(self) -> str:
        """Assess overall execution quality"""
        
        fill_rate = self.execution_stats['orders_filled'] / max(self.execution_stats['orders_processed'], 1)
        avg_fill_time = self.fill_monitor.execution_metrics['avg_fill_time']
        
        if fill_rate > 0.95 and avg_fill_time < 60:
            return 'EXCELLENT'
        elif fill_rate > 0.90 and avg_fill_time < 120:
            return 'GOOD'
        elif fill_rate > 0.80 and avg_fill_time < 300:
            return 'ACCEPTABLE'
        else:
            return 'POOR'
