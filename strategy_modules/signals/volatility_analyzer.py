import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional
from datetime import datetime, timedelta
from scipy import stats
import structlog

logger = structlog.get_logger()

class VolatilityAnalyzer:
    """
    Core volatility analysis engine
    Identifies when IV is mispriced relative to historical patterns
    """
    
    def __init__(self, lookback_days: int = 252):
        self.lookback_days = lookback_days
        self.volatility_history = {}
        self.regime_states = {}
        
    def calculate_realized_volatility(self, 
                                    price_series: pd.Series,
                                    window: int = 20) -> pd.Series:
        """Calculate realized volatility using various methods"""
        
        # Log returns
        log_returns = np.log(price_series / price_series.shift(1))
        
        # Standard close-to-close volatility
        cc_vol = log_returns.rolling(window).std() * np.sqrt(252)
        
        # Parkinson volatility (using high-low)
        # More accurate for gappy markets
        # This would need high/low data in production
        
        return cc_vol
        
    def calculate_volatility_metrics(self, 
                                   spot: float,
                                   iv_series: pd.Series,
                                   realized_vol: pd.Series) -> Dict:
        """Calculate comprehensive volatility metrics"""
        
        current_iv = iv_series.iloc[-1]
        current_rv = realized_vol.iloc[-1]
        
        # IV/RV ratio - key metric
        iv_rv_ratio = current_iv / current_rv if current_rv > 0 else 1.0
        
        # IV percentile rank
        iv_rank = stats.percentileofscore(iv_series.dropna(), current_iv)
        
        # IV z-score
        iv_mean = iv_series.mean()
        iv_std = iv_series.std()
        iv_zscore = (current_iv - iv_mean) / iv_std if iv_std > 0 else 0
        
        # Volatility term structure
        # In production, calculate across expiration dates
        
        # Mean reversion metrics
        vol_sma_20 = iv_series.rolling(20).mean().iloc[-1]
        vol_sma_50 = iv_series.rolling(50).mean().iloc[-1]
        
        # Volatility momentum
        vol_change_5d = (current_iv - iv_series.iloc[-6]) / iv_series.iloc[-6]
        vol_change_20d = (current_iv - iv_series.iloc[-21]) / iv_series.iloc[-21]
        
        return {
            'current_iv': current_iv,
            'current_rv': current_rv,
            'iv_rv_ratio': iv_rv_ratio,
            'iv_percentile': iv_rank,
            'iv_zscore': iv_zscore,
            'iv_sma20': vol_sma_20,
            'iv_sma50': vol_sma_50,
            'vol_momentum_5d': vol_change_5d,
            'vol_momentum_20d': vol_change_20d,
            'regime': self._identify_regime(iv_zscore, iv_rank, iv_rv_ratio)
        }
        
    def _identify_regime(self, z_score: float, percentile: float, 
                        iv_rv_ratio: float) -> str:
        """Identify current volatility regime"""
        
        if z_score > 2.0 or percentile > 90:
            return "EXTREME_HIGH"
        elif z_score > 1.0 or percentile > 75:
            return "HIGH"
        elif z_score < -2.0 or percentile < 10:
            return "EXTREME_LOW"
        elif z_score < -1.0 or percentile < 25:
            return "LOW"
        else:
            return "NORMAL"
            
    def detect_volatility_events(self, metrics: Dict) -> List[str]:
        """Detect specific volatility patterns that create edge"""
        
        events = []
        
        # Volatility crush setup
        if (metrics['iv_percentile'] > 80 and 
            metrics['vol_momentum_5d'] > 0.20 and
            metrics['iv_rv_ratio'] > 1.3):
            events.append("VOL_CRUSH_SETUP")
            
        # Volatility expansion setup
        if (metrics['iv_percentile'] < 20 and
            metrics['vol_momentum_5d'] < -0.10 and
            metrics['iv_rv_ratio'] < 0.8):
            events.append("VOL_EXPANSION_SETUP")
            
        # Mean reversion setup
        if abs(metrics['iv_zscore']) > 2.0:
            events.append("MEAN_REVERSION_SETUP")
            
        # Regime change detection
        if (metrics['current_iv'] > metrics['iv_sma20'] > metrics['iv_sma50'] and
            metrics['vol_momentum_20d'] > 0.30):
            events.append("VOL_REGIME_BREAKOUT")
            
        return events
