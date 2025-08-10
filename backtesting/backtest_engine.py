from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
from decimal import Decimal
import pandas as pd
import numpy as np
import structlog
from dataclasses import dataclass, field
from collections import defaultdict

logger = structlog.get_logger()

@dataclass
class BacktestConfig:
    """Backtesting configuration"""
    start_date: datetime
    end_date: datetime
    initial_capital: float = 10000.0
    commission_per_contract: float = 0.65
    slippage_pct: float = 0.01  # 1% slippage
    margin_requirement: float = 0.20  # 20% for naked options
    risk_free_rate: float = 0.05
    max_positions: int = 20
    position_sizing: str = "KELLY"  # KELLY, FIXED, PERCENT
    
@dataclass
class BacktestResults:
    """Comprehensive backtest results"""
    total_return: float = 0.0
    annualized_return: float = 0.0
    sharpe_ratio: float = 0.0
    sortino_ratio: float = 0.0
    max_drawdown: float = 0.0
    win_rate: float = 0.0
    profit_factor: float = 0.0
    total_trades: int = 0
    winning_trades: int = 0
    losing_trades: int = 0
    avg_win: float = 0.0
    avg_loss: float = 0.0
    largest_win: float = 0.0
    largest_loss: float = 0.0
    total_commission: float = 0.0
    total_slippage: float = 0.0
    ending_capital: float = 0.0
    equity_curve: pd.Series = field(default_factory=pd.Series)
    trade_log: List[Dict] = field(default_factory=list)
    daily_returns: pd.Series = field(default_factory=pd.Series)
    monthly_returns: pd.Series = field(default_factory=pd.Series)

class BacktestEngine:
    """
    Production-grade backtesting engine
    Simulates real trading conditions with high fidelity
    """
    
    def __init__(self, config: BacktestConfig):
        self.config = config
        self.current_capital = config.initial_capital
        self.positions = {}
        self.closed_trades = []
        self.equity_history = []
        self.current_date = config.start_date
        self.trade_id_counter = 0
        
    def run_backtest(self, 
                    strategy,
                    historical_data: pd.DataFrame) -> BacktestResults:
        """Run complete backtest"""
        
        logger.info("Starting backtest",
                   start=self.config.start_date,
                   end=self.config.end_date,
                   capital=self.config.initial_capital)
                   
        # Initialize results tracking
        daily_pnl = defaultdict(float)
        
        # Iterate through each trading day
        current_date = self.config.start_date
        
        while current_date <= self.config.end_date:
            # Skip weekends
            if current_date.weekday() >= 5:
                current_date += timedelta(days=1)
                continue
                
            self.current_date = current_date
            
            # Get market data for current date
            daily_data = self._get_daily_data(historical_data, current_date)
            
            if daily_data.empty:
                current_date += timedelta(days=1)
                continue
                
            # Update existing positions
            self._update_positions(daily_data)
            
                    # Check exit conditions
        # Set current date in strategy for DTE calculations
        if hasattr(strategy, 'current_date'):
            strategy.current_date = self.current_date
        exit_signals = strategy.check_exits(self.positions, daily_data)
        self._process_exits(exit_signals, daily_data)
            
                    # Generate new signals
        if len(self.positions) < self.config.max_positions:
            # Set current date in strategy for DTE calculations
            if hasattr(strategy, 'current_date'):
                strategy.current_date = self.current_date
            signals = strategy.generate_signals(daily_data)
            self._process_entries(signals, daily_data)
                
            # Calculate daily P&L
            daily_pnl[current_date] = self._calculate_daily_pnl(daily_data)
            
            # Record equity
            self.equity_history.append({
                'date': current_date,
                'equity': self.current_capital,
                'positions': len(self.positions),
                'daily_pnl': daily_pnl[current_date]
            })
            
            current_date += timedelta(days=1)
            
        # Close all remaining positions
        self._close_all_positions(daily_data)
        
        # Calculate results
        results = self._calculate_results(daily_pnl)
        
        return results
        
    def _get_daily_data(self, 
                       historical_data: pd.DataFrame,
                       date: datetime) -> pd.DataFrame:
        """Get data for specific date"""
        
        # Filter data for current date
        mask = historical_data.index.date == date.date()
        return historical_data[mask]
        
    def _update_positions(self, daily_data: pd.DataFrame) -> None:
        """Update position values and Greeks"""
        
        for position_id, position in self.positions.items():
            # Get current option price
            option_data = self._find_option_data(position, daily_data)
            
            if option_data is not None:
                current_quote = option_data
                
                # Update mark-to-market
                position['current_price'] = (current_quote['bid'] + current_quote['ask']) / 2
                position['current_value'] = position['quantity'] * position['current_price'] * 100
                
                # Check for assignment risk (short options)
                if position['quantity'] < 0:
                    self._check_assignment_risk(position, current_quote)
                    
    def _process_entries(self, 
                        signals: List[Dict],
                        daily_data: pd.DataFrame) -> None:
        """Process entry signals"""
        
        for signal in signals:
            # Risk checks
            if not self._check_risk_limits(signal):
                continue
                
            # Position sizing
            position_size = self._calculate_position_size(signal)
            
            if position_size == 0:
                continue
                
            # Get fill price with slippage
            fill_price = self._calculate_fill_price(
                signal, daily_data, is_entry=True
            )
            
            # Calculate margin requirement
            margin_req = self._calculate_margin(signal, position_size)
            
            if margin_req > self.current_capital * 0.5:  # Max 50% margin usage
                logger.warning("Insufficient margin", 
                             required=margin_req,
                             available=self.current_capital)
                continue
                
            # Create position
            position = {
                'id': f"trade_{self.trade_id_counter}",
                'signal_id': signal.get('signal_id'),
                'symbol': signal['symbol'],
                'option_type': signal['option']['option_type'],
                'strike': signal['option']['strike'],
                'expiration': signal['option']['expiration'],
                'quantity': -position_size if signal['strategy'] == 'SELL_PREMIUM' else position_size,
                'entry_date': self.current_date,
                'entry_price': fill_price,
                'entry_value': position_size * fill_price * 100,
                'commission': position_size * self.config.commission_per_contract,
                'strategy': signal['strategy'],
                'entry_iv': signal['option']['implied_volatility'],
                'entry_underlying': signal['option']['underlying_price']
            }
            
            # Deduct cost/credit from capital
            if position['quantity'] < 0:  # Short position
                # Credit received minus commission
                self.current_capital += (position['entry_value'] - position['commission'])
            else:  # Long position
                # Debit paid plus commission  
                self.current_capital -= (position['entry_value'] + position['commission'])
                
            # Store position
            self.positions[position['id']] = position
            self.trade_id_counter += 1
            
            logger.info("Position opened",
                       id=position['id'],
                       symbol=position['symbol'],
                       quantity=position['quantity'],
                       price=position['entry_price'])
                       
    def _process_exits(self,
                      exit_signals: List[Dict],
                      daily_data: pd.DataFrame) -> None:
        """Process exit signals"""
        
        for signal in exit_signals:
            position_id = signal['position_id']
            
            if position_id not in self.positions:
                continue
                
            position = self.positions[position_id]
            
            # Get fill price with slippage
            fill_price = self._calculate_fill_price(
                signal, daily_data, is_entry=False
            )
            
            # Calculate P&L
            exit_value = abs(position['quantity']) * fill_price * 100
            commission = abs(position['quantity']) * self.config.commission_per_contract
            
            if position['quantity'] < 0:  # Short position
                # Buy to close
                pnl = position['entry_value'] - exit_value - position['commission'] - commission
            else:  # Long position
                # Sell to close
                pnl = exit_value - position['entry_value'] - position['commission'] - commission
                
            # Update capital
            self.current_capital += pnl
            
            # Record closed trade
            closed_trade = {
                **position,
                'exit_date': self.current_date,
                'exit_price': fill_price,
                'exit_reason': signal['reason'],
                'pnl': pnl,
                'pnl_percent': pnl / position['entry_value'],
                'days_held': (self.current_date - position['entry_date']).days,
                'exit_commission': commission
            }
            
            self.closed_trades.append(closed_trade)
            
            # Remove from positions
            del self.positions[position_id]
            
            logger.info("Position closed",
                       id=position_id,
                       pnl=pnl,
                       reason=signal['reason'])
                       
    def _calculate_position_size(self, signal: Dict) -> int:
        """Calculate position size based on strategy"""
        
        if self.config.position_sizing == "FIXED":
            return 1
            
        elif self.config.position_sizing == "PERCENT":
            # Risk 2% of capital per trade
            risk_amount = self.current_capital * 0.02
            
            # For short options, max loss is strike - current (for puts)
            if signal['strategy'] == 'SELL_PREMIUM':
                option = signal['option']
                max_loss_per_contract = (option['strike'] - option['underlying_price']) * 100
                
                if max_loss_per_contract > 0:
                    position_size = int(risk_amount / max_loss_per_contract)
                    return min(position_size, 10)  # Cap at 10 contracts
                    
        elif self.config.position_sizing == "KELLY":
            # Simplified Kelly sizing
            win_rate = signal.get('score', 50) / 100
            avg_win_loss_ratio = 0.5  # Conservative estimate
            
            kelly_pct = (win_rate * avg_win_loss_ratio - (1 - win_rate)) / avg_win_loss_ratio
            kelly_pct = max(0, min(0.25, kelly_pct))  # Cap at 25%
            
            risk_amount = self.current_capital * kelly_pct
            
            # Convert to contracts
            option_price = signal['option']['ask']
            position_size = int(risk_amount / (option_price * 100))
            
            return min(position_size, 10)
            
        return 1
        
    def _calculate_fill_price(self,
                            signal: Dict,
                            daily_data: pd.DataFrame,
                            is_entry: bool) -> float:
        """Calculate realistic fill price with slippage"""
        
        option = signal.get('option') or signal.get('position')
        bid = option.get('bid', 10.0)
        ask = option.get('ask', 10.20)
        
        # Base fill at mid
        mid = (bid + ask) / 2
        spread = ask - bid
        
        # Add slippage based on side
        if signal.get('strategy') == 'SELL_PREMIUM' or signal.get('side') == 'SELL':
            # Selling - fill closer to bid
            slippage = spread * 0.25
            fill_price = mid - slippage
        else:
            # Buying - fill closer to ask
            slippage = spread * 0.25
            fill_price = mid + slippage
            
        # Additional slippage for market conditions
        fill_price *= (1 + self.config.slippage_pct)
        
        return round(fill_price, 2)
        
    def _calculate_margin(self, signal: Dict, position_size: int) -> float:
        """Calculate margin requirement for position"""
        
        if signal['strategy'] != 'SELL_PREMIUM':
            return 0  # Long options don't require margin
            
        option = signal['option']
        
        # CBOE margin formula for naked options
        underlying_price = option['underlying_price']
        strike = option['strike']
        
        # 20% of underlying - OTM amount + premium
        otm_amount = max(0, strike - underlying_price) if option['option_type'] == 'P' else max(0, underlying_price - strike)
        
        margin_per_contract = (0.20 * underlying_price - otm_amount + option['ask']) * 100
        
        return margin_per_contract * position_size
        
    def _check_assignment_risk(self, position: Dict, current_quote: pd.Series) -> None:
        """Check if short option is at risk of assignment"""
        
        # Simple check: if option is ITM and near expiration
        days_to_expiry = (position['expiration'] - self.current_date).days
        
        underlying_price = current_quote.get('underlying_price', 450)
        
        if position['option_type'] == 'P':
            itm = underlying_price < position['strike']
        else:
            itm = underlying_price > position['strike']
            
        if itm and days_to_expiry <= 5:
            logger.warning("Assignment risk detected",
                         position_id=position['id'],
                         dte=days_to_expiry)
            # In real trading, might close position early
            
    def _calculate_daily_pnl(self, daily_data: pd.DataFrame) -> float:
        """Calculate daily P&L including open positions"""
        
        pnl = 0.0
        
        for position in self.positions.values():
            if 'current_value' in position:
                # Mark-to-market P&L
                if position['quantity'] < 0:
                    # Short position
                    mtm_pnl = position['entry_value'] - abs(position['current_value'])
                else:
                    # Long position
                    mtm_pnl = position['current_value'] - position['entry_value']
                    
                pnl += mtm_pnl
                
        return pnl
        
    def _close_all_positions(self, last_data: pd.DataFrame) -> None:
        """Close all remaining positions at end of backtest"""
        
        positions_to_close = list(self.positions.keys())
        
        for position_id in positions_to_close:
            exit_signal = {
                'position_id': position_id,
                'position': self.positions[position_id],
                'reason': 'BACKTEST_END'
            }
            
            self._process_exits([exit_signal], last_data)
            
    def _calculate_results(self, daily_pnl: Dict) -> BacktestResults:
        """Calculate comprehensive backtest results"""
        
        results = BacktestResults()
        
        # Basic metrics
        results.ending_capital = self.current_capital
        results.total_return = (self.current_capital - self.config.initial_capital) / self.config.initial_capital
        
        # Annualized return
        days = (self.config.end_date - self.config.start_date).days
        years = days / 365.25
        results.annualized_return = (1 + results.total_return) ** (1 / years) - 1 if years > 0 else 0
        
        # Trade statistics
        results.total_trades = len(self.closed_trades)
        
        if results.total_trades > 0:
            winning_trades = [t for t in self.closed_trades if t['pnl'] > 0]
            losing_trades = [t for t in self.closed_trades if t['pnl'] <= 0]
            
            results.winning_trades = len(winning_trades)
            results.losing_trades = len(losing_trades)
            results.win_rate = results.winning_trades / results.total_trades
            
            if winning_trades:
                results.avg_win = sum(t['pnl'] for t in winning_trades) / len(winning_trades)
                results.largest_win = max(t['pnl'] for t in winning_trades)
                
            if losing_trades:
                results.avg_loss = sum(t['pnl'] for t in losing_trades) / len(losing_trades)
                results.largest_loss = min(t['pnl'] for t in losing_trades)
                
            # Profit factor
            gross_profit = sum(t['pnl'] for t in winning_trades) if winning_trades else 0
            gross_loss = abs(sum(t['pnl'] for t in losing_trades)) if losing_trades else 1
            results.profit_factor = gross_profit / gross_loss if gross_loss > 0 else 0
            
        # Commission and slippage
        results.total_commission = sum(t['commission'] + t.get('exit_commission', 0) 
                                     for t in self.closed_trades)
        
        # Equity curve and drawdown
        equity_df = pd.DataFrame(self.equity_history)
        if not equity_df.empty:
            equity_df.set_index('date', inplace=True)
            results.equity_curve = equity_df['equity']
            
            # Calculate drawdown
            rolling_max = results.equity_curve.expanding().max()
            drawdown = (results.equity_curve - rolling_max) / rolling_max
            results.max_drawdown = drawdown.min()
            
            # Daily returns
            results.daily_returns = results.equity_curve.pct_change().dropna()
            
            # Sharpe ratio (assuming 252 trading days)
            if len(results.daily_returns) > 1 and results.daily_returns.std() > 0:
                excess_returns = results.daily_returns - self.config.risk_free_rate / 252
                results.sharpe_ratio = np.sqrt(252) * excess_returns.mean() / excess_returns.std()
                
                # Sortino ratio (downside deviation)
                downside_returns = excess_returns[excess_returns < 0]
                if len(downside_returns) > 0 and downside_returns.std() > 0:
                    downside_std = np.sqrt((downside_returns ** 2).mean())
                    results.sortino_ratio = np.sqrt(252) * excess_returns.mean() / downside_std
                    
        # Trade log
        results.trade_log = self.closed_trades
        
        return results
        
    def _find_option_data(self, 
                         position: Dict,
                         market_data: pd.DataFrame):
        """Find option data in market data"""
        
        # Match by strike, expiration, type
        mask = (
            (market_data['strike'] == position['strike']) &
            (market_data['expiration'] == position['expiration']) &
            (market_data['option_type'] == position['option_type'])
        )
        
        matches = market_data[mask]
        
        if not matches.empty:
            return matches.iloc[0]
            
        return None
        
    def _check_risk_limits(self, signal: Dict) -> bool:
        """Check if signal meets risk limits"""
        # Basic risk check - can be expanded
        return True
