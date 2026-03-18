import numpy as np
import py_vollib.black_scholes.greeks.analytical as greeks
import py_vollib.black_scholes.implied_volatility as iv
from typing import Dict, Optional
from loguru import logger

class GreeksEngine:
    """
    Calculates Delta, Theta, Vega, and Gamma using py_vollib.
    Supports targeting specific deltas for strike selection.
    """
    
    @staticmethod
    def calculate_greeks(price: float, underlying: float, strike: float,
                         dte_days: float, risk_free_rate: float,
                         option_type: str) -> Dict[str, float]:
                         
        flag = 'c' if option_type.upper() == 'CE' else 'p'
        t = max(dte_days / 365.0, 0.0001)  # Prevent division by zero
        
        try:
            # IV calculation
            implied_vol = iv.implied_volatility(price, underlying, strike, t, risk_free_rate, flag)
            
            delta = greeks.delta(flag, underlying, strike, t, risk_free_rate, implied_vol)
            theta = greeks.theta(flag, underlying, strike, t, risk_free_rate, implied_vol) / 365.0 # Per day
            vega = greeks.vega(flag, underlying, strike, t, risk_free_rate, implied_vol) / 100.0   # Per 1% IV
            gamma = greeks.gamma(flag, underlying, strike, t, risk_free_rate, implied_vol)
            
            return {
                "iv": implied_vol,
                "delta": delta,
                "theta": theta,
                "vega": vega,
                "gamma": gamma
            }
        except Exception as e:
            logger.error(f"Failed to calculate Greeks for {option_type} {strike}: {e}")
            return {
                "iv": 0.0, "delta": 0.0, "theta": 0.0, "vega": 0.0, "gamma": 0.0
            }

    @staticmethod
    def validate_delta_target(greeks_data: Dict[str, float], target: float, tolerance: float = 0.05) -> bool:
        """
        Validates if a strike's delta is within tolerance of the target delta.
        """
        delta = greeks_data.get("delta", 0.0)
        return abs(abs(delta) - abs(target)) <= tolerance
