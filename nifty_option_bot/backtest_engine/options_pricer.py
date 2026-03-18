import py_vollib.black_scholes.analytical as bs
from typing import Optional
from loguru import logger

class OptionsPricer:
    """
    Estimates historical option premiums if genuine Kite tick data is missing
    using pure Black-Scholes. Assumes flat IV surface if historical IV missing.
    """
    
    @staticmethod
    def estimate_premium(underlying_price: float, strike_price: float, 
                         dte_days: float, implied_vol: float, 
                         risk_free_rate: float, option_type: str) -> float:
        """
        Uses standard Black-Scholes formula to calculate theoretical option premium.
        """
        flag = 'c' if option_type.upper() == 'CE' else 'p'
        # Convert Days to Expiry to Years to Expiry (T for py_vollib)
        t = max(dte_days / 365.0, 0.0001)
        
        # If IV is completely zero (missing data), default to a conservative 15% 
        iv = max(implied_vol, 0.15)
        
        try:
            theoretical_price = bs.black_scholes(flag, underlying_price, strike_price, t, risk_free_rate, iv)
            return round(theoretical_price, 2)
        except Exception as e:
            logger.error(f"Failed to price {option_type} option (Strike {strike_price}, Spot {underlying_price}): {e}")
            return 0.0
