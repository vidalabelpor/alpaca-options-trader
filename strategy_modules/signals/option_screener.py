from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
from decimal import Decimal
import numpy as np
import structlog

logger = structlog.get_logger()

class OptionScreener:
    """
    Screen options for high-probability setups
    Based on volatility analysis and market structure
    """
    
    def __init__(self, volatility_analyzer, greeks_engine):
        self.vol_analyzer = volatility_analyzer
        self.greeks_engine = greeks_engine
        
    def find_premium_selling_opportunities(self,
                                         symbol: str,
                                         options_chain: List[Dict],
                                         volatility_metrics: Dict) -> List[Dict]:
        """Find options to sell when IV is elevated"""
        
        opportunities = []
        
        # Only look for premium selling in high vol regimes
        if volatility_metrics['regime'] not in ['HIGH', 'EXTREME_HIGH']:
            return opportunities
            
        spot_price = options_chain[0]['underlying_price']
        
        for option in options_chain:
            # Calculate days to expiry
            dte = (option['expiration'] - datetime.now()).days
            
            # Focus on 15-45 DTE for theta decay
            if dte < 15 or dte > 45:
                continue
                
            # Calculate moneyness
            moneyness = option['strike'] / spot_price
            
            # Look for 10-20% OTM options
            if option['option_type'] == 'P':
                if moneyness < 0.80 or moneyness > 0.90:
                    continue
            else:  # Call
                if moneyness < 1.10 or moneyness > 1.20:
                    continue
                    
            # Calculate Greeks
            greeks = self.greeks_engine.calculate_all_greeks(
                spot=spot_price,
                strike=option['strike'],
                time_to_expiry=dte/365,
                volatility=option['implied_volatility'],
                option_type=option['option_type']
            )
            
            # Score the opportunity
            score = self._score_premium_selling(
                option, greeks, volatility_metrics
            )
            
            if score > 70:  # Threshold for good opportunities
                opportunities.append({
                    'symbol': symbol,
                    'option': option,
                    'greeks': greeks,
                    'score': score,
                    'strategy': 'SELL_PREMIUM',
                    'rationale': self._generate_rationale(option, volatility_metrics)
                })
                
        # Sort by score
        opportunities.sort(key=lambda x: x['score'], reverse=True)
        
        return opportunities[:5]  # Top 5 only
        
    def find_volatility_arbitrage(self,
                                symbol: str,
                                options_chain: List[Dict],
                                volatility_metrics: Dict) -> List[Dict]:
        """Find calendar spread and volatility arbitrage opportunities"""
        
        opportunities = []
        
        # Group by strike
        strikes = {}
        for option in options_chain:
            key = (option['strike'], option['option_type'])
            if key not in strikes:
                strikes[key] = []
            strikes[key].append(option)
            
        # Look for calendar spread opportunities
        for (strike, opt_type), options in strikes.items():
            if len(options) < 2:
                continue
                
            # Sort by expiration
            options.sort(key=lambda x: x['expiration'])
            
            # Compare front month to back month
            for i in range(len(options) - 1):
                front = options[i]
                back = options[i + 1]
                
                # Check IV differential
                iv_diff = back['implied_volatility'] - front['implied_volatility']
                
                # Large IV differential creates opportunity
                if iv_diff > 0.05:  # 5% IV difference
                    score = self._score_calendar_spread(
                        front, back, volatility_metrics
                    )
                    
                    if score > 60:
                        opportunities.append({
                            'symbol': symbol,
                            'front_month': front,
                            'back_month': back,
                            'iv_differential': iv_diff,
                            'score': score,
                            'strategy': 'CALENDAR_SPREAD',
                            'rationale': f"IV arbitrage: Front IV {front['implied_volatility']:.1%} vs Back IV {back['implied_volatility']:.1%}"
                        })
                        
        return opportunities
        
    def _score_premium_selling(self, option: Dict, greeks: Dict, 
                             vol_metrics: Dict) -> float:
        """Score premium selling opportunity (0-100)"""
        
        score = 0.0
        
        # IV percentile component (0-30 points)
        if vol_metrics['iv_percentile'] > 90:
            score += 30
        elif vol_metrics['iv_percentile'] > 80:
            score += 20
        elif vol_metrics['iv_percentile'] > 70:
            score += 10
            
        # IV/RV ratio component (0-20 points)
        if vol_metrics['iv_rv_ratio'] > 1.5:
            score += 20
        elif vol_metrics['iv_rv_ratio'] > 1.3:
            score += 15
        elif vol_metrics['iv_rv_ratio'] > 1.1:
            score += 10
            
        # Theta component (0-20 points)
        # Higher theta decay is better for selling
        theta_yield = abs(greeks['theta']) / option['ask'] if option['ask'] > 0 else 0
        score += min(20, theta_yield * 100)
        
        # Probability of profit (0-30 points)
        # Using delta as rough probability
        if option['option_type'] == 'P':
            pop = 1 + greeks['delta']  # Put delta is negative
        else:
            pop = 1 - greeks['delta']
            
        score += pop * 30
        
        return score
        
    def _score_calendar_spread(self, front: Dict, back: Dict, 
                             vol_metrics: Dict) -> float:
        """Score calendar spread opportunity"""
        
        score = 0.0
        
        # IV differential (0-40 points)
        iv_diff = back['implied_volatility'] - front['implied_volatility']
        score += min(40, iv_diff * 400)  # 10% diff = 40 points
        
        # Volatility regime (0-30 points)
        if vol_metrics['regime'] in ['LOW', 'NORMAL']:
            score += 30  # Better in low vol environments
        elif vol_metrics['regime'] == 'HIGH':
            score += 15
            
        # Time decay differential (0-30 points)
        front_dte = (front['expiration'] - datetime.now()).days
        back_dte = (back['expiration'] - datetime.now()).days
        
        if 20 <= front_dte <= 40 and 45 <= back_dte <= 90:
            score += 30  # Optimal time spread
        elif 15 <= front_dte <= 45:
            score += 20
            
        return score
        
    def _generate_rationale(self, option: Dict, vol_metrics: Dict) -> str:
        """Generate human-readable trade rationale"""
        
        reasons = []
        
        if vol_metrics['iv_percentile'] > 80:
            reasons.append(f"IV at {vol_metrics['iv_percentile']:.0f}th percentile")
            
        if vol_metrics['iv_rv_ratio'] > 1.3:
            reasons.append(f"IV trading {vol_metrics['iv_rv_ratio']:.2f}x realized vol")
            
        if vol_metrics['regime'] == 'EXTREME_HIGH':
            reasons.append("Extreme high volatility regime")
            
        return " | ".join(reasons)
