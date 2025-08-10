import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from typing import Dict, List
import seaborn as sns
from datetime import datetime
import structlog

logger = structlog.get_logger()

class PerformanceAnalyzer:
    """
    Analyze and visualize backtest results
    Generate institutional-quality reports
    """
    
    def __init__(self, results):
        self.results = results
        
    def generate_report(self, output_path: str = "backtest_report.html") -> None:
        """Generate comprehensive HTML report"""
        
        # Create plots
        self._plot_equity_curve()
        self._plot_drawdown()
        self._plot_returns_distribution()
        self._plot_monthly_returns()
        self._plot_trade_analysis()
        
        # Generate statistics tables
        stats_df = self._create_statistics_table()
        trade_metrics_df = self._create_trade_metrics_table()
        
        # Create HTML report
        html_content = self._generate_html_report(
            stats_df, trade_metrics_df
        )
        
        with open(output_path, 'w') as f:
            f.write(html_content)
            
        logger.info("Report generated", path=output_path)
        
    def _plot_equity_curve(self) -> None:
        """Plot equity curve with benchmark comparison"""
        
        fig, ax = plt.subplots(figsize=(12, 6))
        
        # Plot equity curve
        self.results.equity_curve.plot(ax=ax, label='Strategy', linewidth=2)
        
        # Add buy-and-hold benchmark
        initial = self.results.equity_curve.iloc[0]
        benchmark = initial * (1 + self.results.daily_returns.mean() * 
                             np.arange(len(self.results.equity_curve)))
        
        ax.plot(self.results.equity_curve.index, benchmark, 
               label='Buy & Hold', linestyle='--', alpha=0.7)
        
        ax.set_title('Equity Curve', fontsize=16)
        ax.set_xlabel('Date')
        ax.set_ylabel('Portfolio Value ($)')
        ax.legend()
        ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig('equity_curve.png', dpi=300)
        plt.close()
        
    def _plot_drawdown(self) -> None:
        """Plot drawdown chart"""
        
        fig, ax = plt.subplots(figsize=(12, 4))
        
        # Calculate drawdown series
        rolling_max = self.results.equity_curve.expanding().max()
        drawdown = (self.results.equity_curve - rolling_max) / rolling_max * 100
        
        # Fill area chart
        ax.fill_between(drawdown.index, 0, drawdown.values, 
                       color='red', alpha=0.3)
        ax.plot(drawdown.index, drawdown.values, color='red', linewidth=1)
        
        ax.set_title('Drawdown Analysis', fontsize=16)
        ax.set_xlabel('Date')
        ax.set_ylabel('Drawdown (%)')
        ax.grid(True, alpha=0.3)
        
        # Add max drawdown line
        max_dd_idx = drawdown.idxmin()
        ax.axhline(y=drawdown.min(), color='darkred', 
                  linestyle='--', alpha=0.7)
        ax.text(max_dd_idx, drawdown.min() - 1, 
               f'Max Drawdown: {drawdown.min():.2f}%',
               ha='center')
        
        plt.tight_layout()
        plt.savefig('drawdown.png', dpi=300)
        plt.close()
        
    def _plot_returns_distribution(self) -> None:
        """Plot returns distribution with statistics"""
        
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))
        
        # Daily returns histogram
        self.results.daily_returns.hist(bins=50, ax=ax1, alpha=0.7)
        ax1.axvline(x=self.results.daily_returns.mean(), 
                   color='red', linestyle='--', label='Mean')
        ax1.set_title('Daily Returns Distribution')
        ax1.set_xlabel('Daily Return (%)')
        ax1.set_ylabel('Frequency')
        ax1.legend()
        
        # Q-Q plot
        from scipy import stats
        stats.probplot(self.results.daily_returns, dist="norm", plot=ax2)
        ax2.set_title('Q-Q Plot (Normality Test)')
        
        plt.tight_layout()
        plt.savefig('returns_distribution.png', dpi=300)
        plt.close()
        
    def _plot_monthly_returns(self) -> None:
        """Plot monthly returns heatmap"""
        
        # Convert to monthly returns
        monthly = self.results.equity_curve.resample('M').last()
        monthly_returns = monthly.pct_change().dropna()
        
        if monthly_returns.empty:
            return
            
        # Reshape for heatmap
        returns_matrix = pd.DataFrame(
            index=range(1, 13),
            columns=monthly_returns.index.year.unique()
        )
        
        for date, ret in monthly_returns.items():
            returns_matrix.loc[date.month, date.year] = ret * 100
            
        # Fill NaN values with 0
        returns_matrix = returns_matrix.fillna(0)
        
        # Create heatmap
        fig, ax = plt.subplots(figsize=(12, 8))
        
        sns.heatmap(returns_matrix, 
                   annot=True, 
                   fmt='.1f',
                   cmap='RdYlGn',
                   center=0,
                   cbar_kws={'label': 'Return (%)'},
                   ax=ax)
                   
        ax.set_title('Monthly Returns Heatmap', fontsize=16)
        ax.set_xlabel('Year')
        ax.set_ylabel('Month')
        
        plt.tight_layout()
        plt.savefig('monthly_returns.png', dpi=300)
        plt.close()
        
    def _plot_trade_analysis(self) -> None:
        """Plot trade analysis charts"""
        
        if not self.results.trade_log:
            return
            
        trades_df = pd.DataFrame(self.results.trade_log)
        
        fig, axes = plt.subplots(2, 2, figsize=(12, 10))
        
        # P&L distribution
        trades_df['pnl'].hist(bins=30, ax=axes[0, 0], alpha=0.7)
        axes[0, 0].set_title('P&L Distribution')
        axes[0, 0].set_xlabel('P&L ($)')
        
        # Win/Loss by strategy
        if 'strategy' in trades_df.columns:
            strategy_pnl = trades_df.groupby('strategy')['pnl'].agg(['sum', 'count', 'mean'])
            strategy_pnl['sum'].plot(kind='bar', ax=axes[0, 1])
            axes[0, 1].set_title('P&L by Strategy')
            axes[0, 1].set_ylabel('Total P&L ($)')
            
        # Trade duration
        trades_df['days_held'].hist(bins=20, ax=axes[1, 0], alpha=0.7)
        axes[1, 0].set_title('Trade Duration Distribution')
        axes[1, 0].set_xlabel('Days Held')
        
        # Cumulative P&L
        trades_df['cumulative_pnl'] = trades_df['pnl'].cumsum()
        trades_df['cumulative_pnl'].plot(ax=axes[1, 1])
        axes[1, 1].set_title('Cumulative P&L')
        axes[1, 1].set_xlabel('Trade Number')
        axes[1, 1].set_ylabel('Cumulative P&L ($)')
        
        plt.tight_layout()
        plt.savefig('trade_analysis.png', dpi=300)
        plt.close()
        
    def _create_statistics_table(self) -> pd.DataFrame:
        """Create summary statistics table"""
        
        stats = {
            'Total Return': f"{self.results.total_return:.2%}",
            'Annualized Return': f"{self.results.annualized_return:.2%}",
            'Sharpe Ratio': f"{self.results.sharpe_ratio:.2f}",
            'Sortino Ratio': f"{self.results.sortino_ratio:.2f}",
            'Max Drawdown': f"{self.results.max_drawdown:.2%}",
            'Win Rate': f"{self.results.win_rate:.2%}",
            'Profit Factor': f"{self.results.profit_factor:.2f}",
            'Total Trades': self.results.total_trades,
            'Avg Win': f"${self.results.avg_win:.2f}",
            'Avg Loss': f"${self.results.avg_loss:.2f}",
            'Largest Win': f"${self.results.largest_win:.2f}",
            'Largest Loss': f"${self.results.largest_loss:.2f}",
            'Total Commission': f"${self.results.total_commission:.2f}",
            'Ending Capital': f"${self.results.ending_capital:.2f}"
        }
        
        return pd.DataFrame(list(stats.items()), 
                          columns=['Metric', 'Value'])
                          
    def _create_trade_metrics_table(self) -> pd.DataFrame:
        """Create trade metrics table"""
        
        if not self.results.trade_log:
            return pd.DataFrame()
            
        trades_df = pd.DataFrame(self.results.trade_log)
        
        # Group by strategy if available
        if 'strategy' in trades_df.columns:
            strategy_metrics = trades_df.groupby('strategy').agg({
                'pnl': ['count', 'sum', 'mean'],
                'days_held': 'mean'
            }).round(2)
            
            return strategy_metrics
            
        return pd.DataFrame()
        
    def _generate_html_report(self, stats_df: pd.DataFrame, trade_metrics_df: pd.DataFrame) -> str:
        """Generate HTML report content"""
        
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Backtest Report</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 20px; }}
                .header {{ background-color: #f0f0f0; padding: 20px; border-radius: 5px; }}
                .section {{ margin: 20px 0; }}
                table {{ border-collapse: collapse; width: 100%; }}
                th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
                th {{ background-color: #f2f2f2; }}
                .metric {{ font-weight: bold; }}
            </style>
        </head>
        <body>
            <div class="header">
                <h1>Options Trading Backtest Report</h1>
                <p>Generated on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
            </div>
            
            <div class="section">
                <h2>Performance Summary</h2>
                {stats_df.to_html(index=False) if not stats_df.empty else '<p>No data available</p>'}
            </div>
            
            <div class="section">
                <h2>Trade Analysis</h2>
                {trade_metrics_df.to_html() if not trade_metrics_df.empty else '<p>No trade data available</p>'}
            </div>
            
            <div class="section">
                <h2>Charts</h2>
                <p>The following charts have been generated:</p>
                <ul>
                    <li>Equity Curve (equity_curve.png)</li>
                    <li>Drawdown Analysis (drawdown.png)</li>
                    <li>Returns Distribution (returns_distribution.png)</li>
                    <li>Monthly Returns Heatmap (monthly_returns.png)</li>
                    <li>Trade Analysis (trade_analysis.png)</li>
                </ul>
            </div>
        </body>
        </html>
        """
        
        return html
