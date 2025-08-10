from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
import structlog
import json
import statistics

logger = structlog.get_logger()

class FillMonitor:
    """
    Monitors order fills and execution quality
    Provides slippage analysis and performance metrics
    """
    
    def __init__(self):
        self.fill_history = []
        self.slippage_analysis = {}
        self.execution_metrics = {
            'total_fills': 0,
            'total_volume': 0,
            'avg_fill_time': 0.0,
            'fill_rate': 0.0,
            'positive_slippage_count': 0,
            'negative_slippage_count': 0
        }
        
    def record_fill(self, order: Dict, fill_data: Dict, market_data: Dict) -> Dict:
        """Record a new fill with slippage analysis"""
        
        fill_record = {
            'order_id': order['order_id'],
            'symbol': order['symbol'],
            'side': order['side'],
            'quantity': fill_data['quantity'],
            'fill_price': fill_data['price'],
            'fill_time': datetime.now().isoformat(),
            'order_submit_time': order.get('created_at'),
            'market_conditions': self._analyze_market_conditions(market_data),
            'slippage_analysis': self._calculate_slippage(order, fill_data, market_data)
        }
        
        # Calculate fill timing
        if order.get('created_at'):
            submit_time = datetime.fromisoformat(order['created_at'])
            fill_time = datetime.now()
            fill_duration = (fill_time - submit_time).total_seconds()
            fill_record['fill_duration_seconds'] = fill_duration
        else:
            fill_record['fill_duration_seconds'] = None
            
        # Store fill record
        self.fill_history.append(fill_record)
        
        # Update metrics
        self._update_execution_metrics(fill_record)
        
        # Analyze slippage patterns
        self._analyze_slippage_patterns(fill_record)
        
        logger.info("Fill recorded",
                   order_id=order['order_id'],
                   symbol=order['symbol'],
                   slippage=fill_record['slippage_analysis']['slippage_amount'])
                   
        return fill_record
        
    def _analyze_market_conditions(self, market_data: Dict) -> Dict:
        """Analyze market conditions at time of fill"""
        
        bid = market_data.get('bid', 0)
        ask = market_data.get('ask', 0)
        mid = (bid + ask) / 2
        spread = ask - bid
        spread_pct = (spread / mid) * 100 if mid > 0 else 0
        
        # Categorize market conditions
        if spread_pct > 5.0:
            condition = 'WIDE_SPREAD'
        elif spread_pct > 2.0:
            condition = 'MODERATE_SPREAD'
        else:
            condition = 'TIGHT_SPREAD'
            
        return {
            'bid': bid,
            'ask': ask,
            'mid': mid,
            'spread': spread,
            'spread_pct': spread_pct,
            'condition': condition,
            'timestamp': datetime.now().isoformat()
        }
        
    def _calculate_slippage(self, order: Dict, fill_data: Dict, market_data: Dict) -> Dict:
        """Calculate slippage relative to expected price"""
        
        fill_price = fill_data['price']
        side = order['side']
        
        # Determine expected price
        if order.get('limit_price'):
            # Limit order - compare to limit
            expected_price = order['limit_price']
            slippage_type = 'LIMIT_VS_FILL'
        else:
            # Market order - compare to mid
            expected_price = (market_data['bid'] + market_data['ask']) / 2
            slippage_type = 'MID_VS_FILL'
            
        # Calculate slippage
        if side == 'BUY':
            slippage_amount = fill_price - expected_price
            slippage_pct = (slippage_amount / expected_price) * 100 if expected_price > 0 else 0
        else:  # SELL
            slippage_amount = expected_price - fill_price
            slippage_pct = (slippage_amount / expected_price) * 100 if expected_price > 0 else 0
            
        # Categorize slippage
        if slippage_amount < 0:
            slippage_category = 'POSITIVE'  # Better than expected
        elif slippage_amount == 0:
            slippage_category = 'ZERO'
        else:
            slippage_category = 'NEGATIVE'  # Worse than expected
            
        return {
            'expected_price': expected_price,
            'slippage_amount': slippage_amount,
            'slippage_pct': slippage_pct,
            'slippage_category': slippage_category,
            'slippage_type': slippage_type
        }
        
    def _update_execution_metrics(self, fill_record: Dict) -> None:
        """Update execution performance metrics"""
        
        self.execution_metrics['total_fills'] += 1
        self.execution_metrics['total_volume'] += fill_record['quantity']
        
        # Update fill rate (would need total orders for accurate calculation)
        # For now, assume 100% if we have fills
        
        # Update average fill time
        if fill_record.get('fill_duration_seconds'):
            current_avg = self.execution_metrics['avg_fill_time']
            total_fills = self.execution_metrics['total_fills']
            
            # Rolling average
            new_avg = ((current_avg * (total_fills - 1)) + fill_record['fill_duration_seconds']) / total_fills
            self.execution_metrics['avg_fill_time'] = new_avg
            
        # Update slippage counts
        slippage_category = fill_record['slippage_analysis']['slippage_category']
        if slippage_category == 'POSITIVE':
            self.execution_metrics['positive_slippage_count'] += 1
        elif slippage_category == 'NEGATIVE':
            self.execution_metrics['negative_slippage_count'] += 1
            
    def _analyze_slippage_patterns(self, fill_record: Dict) -> None:
        """Analyze slippage patterns for strategy improvement"""
        
        symbol = fill_record['symbol']
        side = fill_record['side']
        slippage = fill_record['slippage_analysis']
        
        # Initialize symbol analysis if needed
        if symbol not in self.slippage_analysis:
            self.slippage_analysis[symbol] = {
                'total_fills': 0,
                'avg_slippage': 0.0,
                'slippage_std': 0.0,
                'side_analysis': {
                    'BUY': {'count': 0, 'avg_slippage': 0.0, 'slippages': []},
                    'SELL': {'count': 0, 'avg_slippage': 0.0, 'slippages': []}
                }
            }
            
        # Update symbol analysis
        symbol_data = self.slippage_analysis[symbol]
        symbol_data['total_fills'] += 1
        
        # Update side-specific analysis
        side_data = symbol_data['side_analysis'][side]
        side_data['count'] += 1
        side_data['slippages'].append(slippage['slippage_amount'])
        
        # Calculate new averages
        side_data['avg_slippage'] = statistics.mean(side_data['slippages'])
        
        # Calculate overall symbol averages
        all_slippages = []
        for side_info in symbol_data['side_analysis'].values():
            all_slippages.extend(side_info['slippages'])
            
        if all_slippages:
            symbol_data['avg_slippage'] = statistics.mean(all_slippages)
            symbol_data['slippage_std'] = statistics.stdev(all_slippages) if len(all_slippages) > 1 else 0
            
    def get_execution_summary(self, symbol: str = None, timeframe: str = '1D') -> Dict:
        """Get execution performance summary"""
        
        if symbol:
            return self._get_symbol_summary(symbol)
        else:
            return self._get_overall_summary(timeframe)
            
    def _get_symbol_summary(self, symbol: str) -> Dict:
        """Get execution summary for specific symbol"""
        
        if symbol not in self.slippage_analysis:
            return {'error': f'No data for symbol {symbol}'}
            
        data = self.slippage_analysis[symbol]
        
        return {
            'symbol': symbol,
            'total_fills': data['total_fills'],
            'avg_slippage': data['avg_slippage'],
            'slippage_std': data['slippage_std'],
            'side_analysis': data['side_analysis'],
            'performance_rating': self._calculate_performance_rating(data)
        }
        
    def _get_overall_summary(self, timeframe: str) -> Dict:
        """Get overall execution summary"""
        
        # Filter by timeframe if needed
        if timeframe == '1D':
            cutoff_time = datetime.now() - timedelta(days=1)
        elif timeframe == '1W':
            cutoff_time = datetime.now() - timedelta(weeks=1)
        elif timeframe == '1M':
            cutoff_time = datetime.now() - timedelta(days=30)
        else:
            cutoff_time = datetime.min
            
        # Filter recent fills
        recent_fills = [
            f for f in self.fill_history 
            if datetime.fromisoformat(f['fill_time']) > cutoff_time
        ]
        
        if not recent_fills:
            return {'error': f'No data for timeframe {timeframe}'}
            
        # Calculate metrics
        total_volume = sum(f['quantity'] for f in recent_fills)
        avg_slippage = statistics.mean(f['slippage_analysis']['slippage_amount'] for f in recent_fills)
        
        # Slippage distribution
        slippage_categories = {}
        for f in recent_fills:
            category = f['slippage_analysis']['slippage_category']
            slippage_categories[category] = slippage_categories.get(category, 0) + 1
            
        return {
            'timeframe': timeframe,
            'total_fills': len(recent_fills),
            'total_volume': total_volume,
            'avg_slippage': avg_slippage,
            'slippage_distribution': slippage_categories,
            'execution_metrics': self.execution_metrics
        }
        
    def _calculate_performance_rating(self, data: Dict) -> str:
        """Calculate performance rating based on slippage"""
        
        avg_slippage = data['avg_slippage']
        
        if avg_slippage < -0.01:  # Better than expected by 1%
            return 'EXCELLENT'
        elif avg_slippage < 0:
            return 'GOOD'
        elif avg_slippage < 0.01:  # Within 1%
            return 'ACCEPTABLE'
        elif avg_slippage < 0.02:  # Within 2%
            return 'POOR'
        else:
            return 'VERY_POOR'
            
    def get_slippage_alerts(self, threshold: float = 0.02) -> List[Dict]:
        """Get alerts for fills with excessive slippage"""
        
        alerts = []
        
        for fill in self.fill_history[-100:]:  # Check last 100 fills
            slippage_pct = abs(fill['slippage_analysis']['slippage_pct'])
            
            if slippage_pct > threshold:
                alerts.append({
                    'alert_type': 'HIGH_SLIPPAGE',
                    'severity': 'HIGH' if slippage_pct > 0.05 else 'MEDIUM',
                    'fill_record': fill,
                    'slippage_pct': slippage_pct,
                    'timestamp': fill['fill_time']
                })
                
        return sorted(alerts, key=lambda x: x['slippage_pct'], reverse=True)
        
    def export_fill_data(self, format: str = 'json') -> str:
        """Export fill data for analysis"""
        
        if format == 'json':
            return json.dumps(self.fill_history, indent=2)
        elif format == 'csv':
            # Convert to CSV format
            if not self.fill_history:
                return ""
                
            headers = list(self.fill_history[0].keys())
            csv_lines = [','.join(headers)]
            
            for fill in self.fill_history:
                row = []
                for header in headers:
                    value = fill.get(header, '')
                    if isinstance(value, dict):
                        value = json.dumps(value)
                    row.append(str(value))
                csv_lines.append(','.join(row))
                
            return '\n'.join(csv_lines)
        else:
            return f"Unsupported format: {format}"
