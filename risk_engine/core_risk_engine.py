from typing import Dict, List, Optional, Tuple
from decimal import Decimal
import structlog
from datetime import datetime, timedelta

from .risk_limits import RiskLimitsManager, RiskLimits
from strategy_modules.greeks.portfolio_greeks import PortfolioGreeks

logger = structlog.get_logger()

class CoreRiskEngine:
    """
    The Core Risk Engine - Your Trading Guardian
    
    This engine has veto power over ALL trading decisions.
    When risk says NO, the trade doesn't happen. Period.
    """
    
    def __init__(self, risk_limits: RiskLimitsManager):
        self.risk_limits = risk_limits
        self.portfolio_state = {
            'current_positions': 0,
            'daily_pnl': 0.0,
            'weekly_pnl': 0.0,
            'high_water_mark': 0.0,
            'current_equity': 0.0,
            'available_margin': 0.0,
            'excess_liquidity': 0.0
        }
        self.trade_history = []
        self.risk_events = []
        
    def pre_trade_risk_check(self, 
                            trade_params: Dict,
                            portfolio_greeks: PortfolioGreeks,
                            account_info: Dict) -> Tuple[bool, List[str]]:
        """
        Comprehensive pre-trade risk check
        
        Returns:
            Tuple[bool, List[str]]: (approved, list of warnings/violations)
        """
        warnings = []
        approved = True
        
        # Update portfolio state
        self._update_portfolio_state(account_info)
        
        # 1. Position Limits Check
        if not self._check_position_limits(trade_params):
            approved = False
            warnings.append("Position limits violated")
            
        # 2. Greek Limits Check
        if not self._check_greek_limits(portfolio_greeks):
            approved = False
            warnings.append("Greek limits exceeded")
            
        # 3. Margin Requirements Check
        if not self._check_margin_requirements(trade_params, account_info):
            approved = False
            warnings.append("Insufficient margin")
            
        # 4. Time Decay Check
        if not self._check_expiry_limits(trade_params):
            approved = False
            warnings.append("Expiry limits violated")
            
        # 5. Volatility Check
        if not self._check_volatility_limits(trade_params):
            approved = False
            warnings.append("Volatility limits exceeded")
            
        # 6. P&L Protection Check
        if not self._check_pnl_limits():
            approved = False
            warnings.append("P&L limits exceeded")
            
        # 7. Concentration Risk Check
        if not self._check_concentration_risk(trade_params):
            approved = False
            warnings.append("Concentration risk too high")
            
        # Log the risk check result
        if approved:
            logger.info("Trade approved by risk engine", trade_id=trade_params.get('trade_id'))
        else:
            logger.warning("Trade rejected by risk engine", 
                         trade_id=trade_params.get('trade_id'),
                         warnings=warnings)
            self._record_risk_event("TRADE_REJECTED", warnings)
            
        return approved, warnings
    
    def post_trade_risk_update(self, trade_result: Dict) -> None:
        """Update risk metrics after trade execution"""
        self.trade_history.append({
            'timestamp': datetime.now(),
            'trade_id': trade_result.get('trade_id'),
            'symbol': trade_result.get('symbol'),
            'quantity': trade_result.get('quantity'),
            'pnl': trade_result.get('realized_pnl', 0),
            'risk_metrics': trade_result.get('risk_metrics', {})
        })
        
        # Update portfolio state
        self._update_portfolio_state_from_trade(trade_result)
        
        # Check for post-trade violations
        self._post_trade_risk_check()
    
    def emergency_position_close(self, symbol: str, reason: str) -> Dict:
        """Emergency position closure due to risk violation"""
        logger.critical("Emergency position close triggered", 
                       symbol=symbol, reason=reason)
        
        self._record_risk_event("EMERGENCY_CLOSE", [reason])
        
        return {
            'action': 'EMERGENCY_CLOSE',
            'symbol': symbol,
            'reason': reason,
            'timestamp': datetime.now(),
            'priority': 'IMMEDIATE'
        }
    
    def get_risk_dashboard(self) -> Dict:
        """Get comprehensive risk dashboard data"""
        return {
            'portfolio_state': self.portfolio_state,
            'risk_limits': self.risk_limits.limits,
            'recent_violations': self.risk_limits.get_violations(),
            'risk_events': self.risk_events[-10:],  # Last 10 events
            'trade_history_summary': self._get_trade_summary(),
            'risk_metrics': self._calculate_risk_metrics()
        }
    
    def _check_position_limits(self, trade_params: Dict) -> bool:
        """Check position size and count limits"""
        quantity = abs(trade_params.get('quantity', 0))
        return self.risk_limits.check_position_limit(
            quantity, 
            self.portfolio_state['current_positions']
        )
    
    def _check_greek_limits(self, portfolio_greeks: PortfolioGreeks) -> bool:
        """Check if portfolio Greeks are within limits"""
        greeks_dict = {
            'delta_dollars': portfolio_greeks.delta_dollars,
            'gamma': portfolio_greeks.total_gamma,
            'vega': portfolio_greeks.total_vega,
            'theta': portfolio_greeks.total_theta
        }
        return self.risk_limits.check_greek_limits(greeks_dict)
    
    def _check_margin_requirements(self, trade_params: Dict, account_info: Dict) -> bool:
        """Check margin requirements"""
        required_margin = trade_params.get('required_margin', 0)
        available_margin = account_info.get('available_margin', 0)
        excess_liquidity = account_info.get('excess_liquidity', 0)
        
        return self.risk_limits.check_margin_requirement(
            required_margin, available_margin, excess_liquidity
        )
    
    def _check_expiry_limits(self, trade_params: Dict) -> bool:
        """Check expiry date limits"""
        days_to_expiry = trade_params.get('days_to_expiry', 0)
        
        if days_to_expiry < self.risk_limits.limits.min_days_to_expiry:
            self.risk_limits._add_violation(
                f"Expiry too close: {days_to_expiry} days, minimum is {self.risk_limits.limits.min_days_to_expiry}"
            )
            return False
            
        if days_to_expiry > self.risk_limits.limits.max_days_to_expiry:
            self.risk_limits._add_violation(
                f"Expiry too far: {days_to_expiry} days, maximum is {self.risk_limits.limits.max_days_to_expiry}"
            )
            return False
            
        return True
    
    def _check_volatility_limits(self, trade_params: Dict) -> bool:
        """Check implied volatility percentile limits"""
        iv_percentile = trade_params.get('iv_percentile', 50.0)
        trade_type = trade_params.get('trade_type', 'UNKNOWN')
        
        if trade_type in ['BUY', 'LONG'] and iv_percentile > self.risk_limits.limits.max_iv_percentile:
            self.risk_limits._add_violation(
                f"IV too high for {trade_type}: {iv_percentile:.1f}%, max is {self.risk_limits.limits.max_iv_percentile:.1f}%"
            )
            return False
            
        if trade_type in ['SELL', 'SHORT'] and iv_percentile < self.risk_limits.limits.min_iv_percentile:
            self.risk_limits._add_violation(
                f"IV too low for {trade_type}: {iv_percentile:.1f}%, min is {self.risk_limits.limits.min_iv_percentile:.1f}%"
            )
            return False
            
        return True
    
    def _check_pnl_limits(self) -> bool:
        """Check P&L and drawdown limits"""
        daily_pnl = self.portfolio_state['daily_pnl']
        weekly_pnl = self.portfolio_state['weekly_pnl']
        current_equity = self.portfolio_state['current_equity']
        high_water_mark = self.portfolio_state['high_water_mark']
        
        # Daily loss limit
        if daily_pnl < -self.risk_limits.limits.max_daily_loss:
            self.risk_limits._add_violation(
                f"Daily loss ${daily_pnl:.0f} exceeds limit ${self.risk_limits.limits.max_daily_loss:.0f}"
            )
            return False
            
        # Weekly loss limit
        if weekly_pnl < -self.risk_limits.limits.max_weekly_loss:
            self.risk_limits._add_violation(
                f"Weekly loss ${weekly_pnl:.0f} exceeds limit ${self.risk_limits.limits.max_weekly_loss:.0f}"
            )
            return False
            
        # Drawdown limit
        if high_water_mark > 0:
            drawdown = (high_water_mark - current_equity) / high_water_mark
            if drawdown > self.risk_limits.limits.max_drawdown:
                self.risk_limits._add_violation(
                    f"Drawdown {drawdown:.1%} exceeds limit {self.risk_limits.limits.max_drawdown:.1%}"
                )
                return False
                
        return True
    
    def _check_concentration_risk(self, trade_params: Dict) -> bool:
        """Check symbol concentration limits"""
        symbol = trade_params.get('symbol', '')
        position_value = trade_params.get('position_value', 0)
        total_portfolio_value = self.portfolio_state.get('current_equity', 1)
        
        if total_portfolio_value > 0:
            concentration = position_value / total_portfolio_value
            if concentration > self.risk_limits.limits.max_symbol_concentration:
                self.risk_limits._add_violation(
                    f"Symbol concentration {concentration:.1%} exceeds limit {self.risk_limits.limits.max_symbol_concentration:.1%}"
                )
                return False
                
        return True
    
    def _update_portfolio_state(self, account_info: Dict) -> None:
        """Update portfolio state from account information"""
        self.portfolio_state.update({
            'current_equity': account_info.get('equity', 0),
            'available_margin': account_info.get('available_margin', 0),
            'excess_liquidity': account_info.get('excess_liquidity', 0)
        })
        
        # Update high water mark
        if self.portfolio_state['current_equity'] > self.portfolio_state['high_water_mark']:
            self.portfolio_state['high_water_mark'] = self.portfolio_state['current_equity']
    
    def _update_portfolio_state_from_trade(self, trade_result: Dict) -> None:
        """Update portfolio state after trade execution"""
        pnl = trade_result.get('realized_pnl', 0)
        
        # Update P&L metrics
        self.portfolio_state['daily_pnl'] += pnl
        self.portfolio_state['weekly_pnl'] += pnl
        
        # Reset daily P&L at market open (you'd implement this based on your market hours)
        # This is a simplified version
        
    def _post_trade_risk_check(self) -> None:
        """Check for violations after trade execution"""
        # Implement post-trade risk checks
        # This could trigger position adjustments or alerts
        pass
    
    def _record_risk_event(self, event_type: str, details: List[str]) -> None:
        """Record risk events for monitoring"""
        self.risk_events.append({
            'timestamp': datetime.now(),
            'event_type': event_type,
            'details': details,
            'portfolio_state': self.portfolio_state.copy()
        })
    
    def _get_trade_summary(self) -> Dict:
        """Get summary of recent trades"""
        if not self.trade_history:
            return {}
            
        recent_trades = self.trade_history[-20:]  # Last 20 trades
        
        return {
            'total_trades': len(recent_trades),
            'profitable_trades': len([t for t in recent_trades if t['pnl'] > 0]),
            'total_pnl': sum(t['pnl'] for t in recent_trades),
            'largest_win': max((t['pnl'] for t in recent_trades), default=0),
            'largest_loss': min((t['pnl'] for t in recent_trades), default=0)
        }
    
    def _calculate_risk_metrics(self) -> Dict:
        """Calculate additional risk metrics"""
        return {
            'sharpe_ratio': self._calculate_sharpe_ratio(),
            'max_drawdown': self._calculate_max_drawdown(),
            'var_95': self._calculate_var_95(),
            'risk_score': self._calculate_risk_score()
        }
    
    def _calculate_sharpe_ratio(self) -> float:
        """Calculate Sharpe ratio (simplified)"""
        # This is a simplified calculation
        # In production, you'd use proper risk-free rate and time periods
        if not self.trade_history:
            return 0.0
            
        returns = [t['pnl'] for t in self.trade_history[-30:]]  # Last 30 trades
        if not returns:
            return 0.0
            
        avg_return = sum(returns) / len(returns)
        std_return = (sum((r - avg_return) ** 2 for r in returns) / len(returns)) ** 0.5
        
        return avg_return / std_return if std_return > 0 else 0.0
    
    def _calculate_max_drawdown(self) -> float:
        """Calculate maximum drawdown"""
        if self.portfolio_state['high_water_mark'] <= 0:
            return 0.0
            
        return (self.portfolio_state['high_water_mark'] - self.portfolio_state['current_equity']) / self.portfolio_state['high_water_mark']
    
    def _calculate_var_95(self) -> float:
        """Calculate 95% Value at Risk (simplified)"""
        if not self.trade_history:
            return 0.0
            
        returns = [t['pnl'] for t in self.trade_history[-100:]]  # Last 100 trades
        if not returns:
            return 0.0
            
        returns.sort()
        var_index = int(len(returns) * 0.05)  # 5th percentile
        return returns[var_index] if var_index < len(returns) else 0.0
    
    def _calculate_risk_score(self) -> float:
        """Calculate overall risk score (0-100, higher = riskier)"""
        score = 0.0
        
        # Position concentration
        if self.portfolio_state['current_positions'] > 0:
            concentration_ratio = self.portfolio_state['current_positions'] / self.risk_limits.limits.max_portfolio_positions
            score += concentration_ratio * 25  # Up to 25 points
            
        # Margin usage
        if self.portfolio_state['available_margin'] > 0:
            margin_usage = 1 - (self.portfolio_state['excess_liquidity'] / self.portfolio_state['available_margin'])
            score += margin_usage * 25  # Up to 25 points
            
        # Drawdown
        drawdown = self._calculate_max_drawdown()
        score += drawdown * 25  # Up to 25 points
        
        # Recent violations
        violation_count = len(self.risk_limits.get_violations())
        score += min(violation_count * 5, 25)  # Up to 25 points
        
        return min(score, 100.0)
