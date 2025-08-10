from typing import Dict, List, Optional, Set
from datetime import datetime, timedelta
import redis
import json
import structlog
from dataclasses import asdict

logger = structlog.get_logger()

class PositionMonitor:
    """
    Real-time position monitoring and alerts
    Tracks P&L, Greeks, and triggers defensive actions
    """
    
    def __init__(self, redis_client: redis.Redis, risk_limits_manager):
        self.redis = redis_client
        self.risk_limits = risk_limits_manager
        self.positions = {}  # position_id -> position_data
        self.pnl_history = []  # Track P&L over time
        self.high_water_mark = 0.0
        self.daily_pnl = 0.0
        self.alerts_triggered = set()
        
    def update_position(self, position_id: str, position_data: Dict) -> Dict:
        """Update position and check for alerts"""
        
        # Create a copy to avoid modifying the original
        position_copy = position_data.copy()
        
        # Convert datetime objects to ISO format strings for JSON serialization
        if 'expiration' in position_copy and isinstance(position_copy['expiration'], datetime):
            position_copy['expiration'] = position_copy['expiration'].isoformat()
        
        # Store position
        self.positions[position_id] = position_copy
        
        # Calculate current P&L
        entry_value = position_copy['quantity'] * position_copy['entry_price'] * 100
        current_value = position_copy['quantity'] * position_copy['current_price'] * 100
        position_pnl = current_value - entry_value
        
        # Update position data with P&L
        position_copy['pnl'] = position_pnl
        position_copy['pnl_percent'] = position_pnl / abs(entry_value) if entry_value != 0 else 0
        
        # Check position-specific alerts
        alerts = self._check_position_alerts(position_id, position_copy)
        
        # Store in Redis
        self.redis.hset(
            f"positions:active",
            position_id,
            json.dumps({
                **position_copy,
                'last_update': datetime.now().isoformat(),
                'alerts': alerts
            })
        )
        
        return {
            'position_id': position_id,
            'pnl': position_pnl,
            'alerts': alerts,
            'action_required': len(alerts) > 0
        }
        
    def close_position(self, position_id: str, close_price: float, close_time: datetime = None) -> Dict:
        """Close a position and record final P&L"""
        
        if position_id not in self.positions:
            raise ValueError(f"Position {position_id} not found")
            
        position = self.positions[position_id]
        close_time = close_time or datetime.now()
        
        # Calculate final P&L
        entry_value = position['quantity'] * position['entry_price'] * 100
        close_value = position['quantity'] * close_price * 100
        final_pnl = close_value - entry_value
        
        # Record position closure
        closed_position = {
            **position,
            'close_price': close_price,
            'close_time': close_time.isoformat(),
            'final_pnl': final_pnl,
            'duration_days': (close_time - position.get('entry_time', close_time)).days
        }
        
        # Store in Redis history
        self.redis.lpush(
            "positions:closed",
            json.dumps(closed_position)
        )
        
        # Remove from active positions
        del self.positions[position_id]
        
        # Update daily P&L
        self.daily_pnl += final_pnl
        
        # Store P&L history
        self.pnl_history.append({
            'timestamp': close_time.isoformat(),
            'pnl': final_pnl,
            'position_id': position_id
        })
        
        logger.info("Position closed", 
                   position_id=position_id,
                   final_pnl=final_pnl,
                   duration_days=closed_position['duration_days'])
        
        return closed_position
        
    def _check_position_alerts(self, position_id: str, position: Dict) -> List[str]:
        """Check for position-specific alerts"""
        
        alerts = []
        
        # Large loss alert
        if position['pnl_percent'] < -0.20:  # 20% loss
            alerts.append(f"LOSS_ALERT: Position down {position['pnl_percent']:.1%}")
            
        # Approaching expiration
        expiration = position['expiration']
        if isinstance(expiration, str):
            expiration = datetime.fromisoformat(expiration)
        days_to_expiry = (expiration - datetime.now()).days
        if days_to_expiry <= 5 and abs(position['quantity']) > 0:
            alerts.append(f"EXPIRY_ALERT: {days_to_expiry} days to expiration")
            
        # Delta exposure
        position_delta = position['greeks']['delta'] * position['quantity'] * 100
        if abs(position_delta) > 500:
            alerts.append(f"DELTA_ALERT: Position delta ${position_delta:.0f}")
            
        # Theta decay
        position_theta = position['greeks']['theta'] * position['quantity'] * 100
        if position_theta < -50:
            alerts.append(f"THETA_ALERT: Losing ${abs(position_theta):.0f}/day")
            
        # Gamma risk
        position_gamma = position['greeks']['gamma'] * position['quantity'] * 100
        if abs(position_gamma) > 25:
            alerts.append(f"GAMMA_ALERT: High gamma risk ${position_gamma:.2f}")
            
        # Vega exposure
        position_vega = position['greeks']['vega'] * position['quantity'] * 100
        if abs(position_vega) > 200:
            alerts.append(f"VEGA_ALERT: High volatility exposure ${position_vega:.0f}")
            
        return alerts
        
    def calculate_portfolio_metrics(self) -> Dict:
        """Calculate current portfolio metrics"""
        
        total_pnl = sum(p.get('pnl', 0) for p in self.positions.values())
        open_positions = len([p for p in self.positions.values() if p['quantity'] != 0])
        
        # Update high water mark
        if total_pnl > self.high_water_mark:
            self.high_water_mark = total_pnl
            
        # Calculate drawdown
        drawdown = (self.high_water_mark - total_pnl) / self.high_water_mark if self.high_water_mark > 0 else 0
        
        # Aggregate Greeks
        total_delta = sum(p['greeks']['delta'] * p['quantity'] * 100 for p in self.positions.values())
        total_gamma = sum(p['greeks']['gamma'] * p['quantity'] * 100 for p in self.positions.values())
        total_theta = sum(p['greeks']['theta'] * p['quantity'] * 100 for p in self.positions.values())
        total_vega = sum(p['greeks']['vega'] * p['quantity'] * 100 for p in self.positions.values())
        
        # Calculate position concentration
        position_values = [abs(p.get('pnl', 0)) for p in self.positions.values()]
        concentration = max(position_values) / sum(position_values) if position_values else 0
        
        # Calculate correlation risk
        correlation_risk = self._calculate_correlation_risk()
        
        metrics = {
            'total_pnl': total_pnl,
            'daily_pnl': self.daily_pnl,
            'high_water_mark': self.high_water_mark,
            'drawdown': drawdown,
            'open_positions': open_positions,
            'total_delta': total_delta,
            'total_gamma': total_gamma,
            'total_theta': total_theta,
            'total_vega': total_vega,
            'position_concentration': concentration,
            'correlation_risk': correlation_risk,
            'timestamp': datetime.now().isoformat()
        }
        
        # Store in Redis
        self.redis.hset("portfolio:metrics", "current", json.dumps(metrics))
        
        # Check portfolio-level alerts
        self._check_portfolio_alerts(metrics)
        
        return metrics
        
    def _calculate_correlation_risk(self) -> float:
        """Calculate portfolio correlation risk"""
        
        if len(self.positions) < 2:
            return 0.0
            
        # Simple correlation risk based on underlying symbols
        symbols = [p.get('underlying', 'UNKNOWN') for p in self.positions.values()]
        unique_symbols = len(set(symbols))
        total_positions = len(symbols)
        
        # Lower diversity = higher correlation risk
        correlation_risk = 1.0 - (unique_symbols / total_positions)
        
        return correlation_risk
        
    def _check_portfolio_alerts(self, metrics: Dict) -> None:
        """Check portfolio-level risk alerts"""
        
        # Daily loss limit
        if metrics['daily_pnl'] < -self.risk_limits.limits.max_daily_loss:
            alert = "DAILY_LOSS_LIMIT: Trading halted"
            if alert not in self.alerts_triggered:
                self.alerts_triggered.add(alert)
                self._trigger_trading_halt("Daily loss limit exceeded")
                
        # Drawdown limit
        if metrics['drawdown'] > self.risk_limits.limits.max_drawdown:
            alert = "DRAWDOWN_LIMIT: Reduce positions"
            if alert not in self.alerts_triggered:
                self.alerts_triggered.add(alert)
                logger.critical("Maximum drawdown exceeded", drawdown=metrics['drawdown'])
                
        # Position concentration
        if metrics['position_concentration'] > self.risk_limits.limits.max_symbol_concentration:
            alert = "CONCENTRATION_ALERT: Reduce largest position"
            if alert not in self.alerts_triggered:
                self.alerts_triggered.add(alert)
                logger.warning("Position concentration too high", concentration=metrics['position_concentration'])
                
        # Correlation risk
        if metrics['correlation_risk'] > 0.7:
            alert = "CORRELATION_ALERT: Portfolio too correlated"
            if alert not in self.alerts_triggered:
                self.alerts_triggered.add(alert)
                logger.warning("High portfolio correlation", correlation=metrics['correlation_risk'])
                
        # Greek limits
        greek_limits_ok = self.risk_limits.check_greek_limits({
            'delta_dollars': metrics['total_delta'] * 450,  # Approximate
            'gamma': metrics['total_gamma'],
            'theta': metrics['total_theta']
        })
        
        if not greek_limits_ok:
            self._suggest_hedges(metrics)
            
    def _trigger_trading_halt(self, reason: str) -> None:
        """Halt all trading activity"""
        
        logger.critical("TRADING HALT TRIGGERED", reason=reason)
        
        # Set halt flag in Redis
        self.redis.set("trading:halt", json.dumps({
            'halted': True,
            'reason': reason,
            'timestamp': datetime.now().isoformat()
        }))
        
        # Could trigger additional actions:
        # - Send alerts to phone/email
        # - Close all positions
        # - Cancel all pending orders
        
    def _suggest_hedges(self, metrics: Dict) -> None:
        """Suggest hedging trades based on current exposure"""
        
        suggestions = []
        
        if metrics['total_delta'] > 500:
            suggestions.append("BUY SPY PUTS to reduce positive delta")
        elif metrics['total_delta'] < -500:
            suggestions.append("BUY SPY CALLS to reduce negative delta")
            
        if abs(metrics['total_gamma']) > 50:
            suggestions.append("SELL ATM OPTIONS to reduce gamma")
            
        if metrics['total_theta'] < -200:
            suggestions.append("CLOSE SHORT-DATED POSITIONS to reduce theta bleed")
            
        if suggestions:
            logger.info("Hedging suggestions", suggestions=suggestions)
            self.redis.lpush("hedging:suggestions", json.dumps({
                'timestamp': datetime.now().isoformat(),
                'suggestions': suggestions,
                'metrics': metrics
            }))
            
    def get_position_summary(self) -> Dict:
        """Get summary of all active positions"""
        
        summary = {
            'total_positions': len(self.positions),
            'long_positions': len([p for p in self.positions.values() if p['quantity'] > 0]),
            'short_positions': len([p for p in self.positions.values() if p['quantity'] < 0]),
            'profitable_positions': len([p for p in self.positions.values() if p.get('pnl', 0) > 0]),
            'losing_positions': len([p for p in self.positions.values() if p.get('pnl', 0) < 0]),
            'positions_by_type': {},
            'risk_by_expiry': {}
        }
        
        # Group by option type
        for position in self.positions.values():
            option_type = position.get('option_type', 'UNKNOWN')
            if option_type not in summary['positions_by_type']:
                summary['positions_by_type'][option_type] = 0
            summary['positions_by_type'][option_type] += 1
            
        # Group by expiry
        for position in self.positions.values():
            days_to_expiry = (position['expiration'] - datetime.now()).days
            if days_to_expiry <= 7:
                expiry_group = 'weeklies'
            elif days_to_expiry <= 30:
                expiry_group = 'monthlies'
            else:
                expiry_group = 'quarterlies'
                
            if expiry_group not in summary['risk_by_expiry']:
                summary['risk_by_expiry'][expiry_group] = 0
            summary['risk_by_expiry'][expiry_group] += 1
            
        return summary
        
    def get_risk_report(self) -> Dict:
        """Generate comprehensive risk report"""
        
        portfolio_metrics = self.calculate_portfolio_metrics()
        position_summary = self.get_position_summary()
        
        # Get recent alerts
        recent_alerts = list(self.alerts_triggered)[-5:]  # Last 5 alerts
        
        # Get hedging suggestions
        hedging_suggestions = []
        raw_suggestions = self.redis.lrange("hedging:suggestions", 0, 4)  # Last 5 suggestions
        for suggestion in raw_suggestions:
            try:
                hedging_suggestions.append(json.loads(suggestion))
            except json.JSONDecodeError:
                continue
                
        report = {
            'timestamp': datetime.now().isoformat(),
            'portfolio_metrics': portfolio_metrics,
            'position_summary': position_summary,
            'recent_alerts': recent_alerts,
            'hedging_suggestions': hedging_suggestions,
            'risk_score': self._calculate_risk_score(portfolio_metrics),
            'action_items': self._generate_action_items(portfolio_metrics, recent_alerts)
        }
        
        # Store report in Redis
        self.redis.set("risk:latest_report", json.dumps(report))
        
        return report
        
    def _calculate_risk_score(self, metrics: Dict) -> float:
        """Calculate overall portfolio risk score (0-100)"""
        
        score = 0.0
        
        # Drawdown risk (25 points)
        drawdown = metrics.get('drawdown', 0)
        score += min(drawdown * 125, 25)  # 20% drawdown = 25 points
        
        # Position concentration (25 points)
        concentration = metrics.get('position_concentration', 0)
        score += min(concentration * 83.33, 25)  # 30% concentration = 25 points
        
        # Correlation risk (25 points)
        correlation = metrics.get('correlation_risk', 0)
        score += correlation * 25
        
        # Greek exposure (25 points)
        total_gamma = abs(metrics.get('total_gamma', 0))
        total_vega = abs(metrics.get('total_vega', 0))
        
        gamma_score = min(total_gamma / 50.0, 12.5)  # 50 gamma = 12.5 points
        vega_score = min(total_vega / 500.0, 12.5)   # 500 vega = 12.5 points
        
        score += gamma_score + vega_score
        
        return min(score, 100.0)
        
    def _generate_action_items(self, metrics: Dict, alerts: List[str]) -> List[str]:
        """Generate actionable items based on current risk state"""
        
        actions = []
        
        # High drawdown
        if metrics.get('drawdown', 0) > 0.15:
            actions.append("Consider reducing position sizes to limit drawdown")
            
        # High concentration
        if metrics.get('position_concentration', 0) > 0.25:
            actions.append("Diversify portfolio by reducing largest position")
            
        # High correlation
        if metrics.get('correlation_risk', 0) > 0.6:
            actions.append("Add uncorrelated positions to reduce portfolio risk")
            
        # High gamma
        if abs(metrics.get('total_gamma', 0)) > 40:
            actions.append("Reduce gamma exposure by closing short-dated positions")
            
        # High theta decay
        if metrics.get('total_theta', 0) < -300:
            actions.append("Close short-dated positions to reduce theta bleed")
            
        # Daily loss approaching limit
        daily_loss_limit = self.risk_limits.limits.max_daily_loss
        if metrics.get('daily_pnl', 0) < -daily_loss_limit * 0.8:
            actions.append("Daily loss approaching limit - consider reducing risk")
            
        return actions
