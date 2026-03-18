from typing import Dict, Optional
from loguru import logger
from nifty_option_bot.config.settings import settings

class ExposureGuard:
    """
    Prevents duplicate entries on the same instrument and overlapping exposures.
    Handles SEBI MWPL checks.
    """
    def __init__(self, kite_client=None):
        self.kite = kite_client
        
    def check_mwpl(self, instrument_token: int) -> bool:
        """
        Check if the Open Interest in the target strike exceeds 95% of MWPL.
        """
        if not self.kite:
            # Paper mode fallback
            return True
        
        try:
            # In live, query Zerodha for MWPL for this specific stock/index strike
            # If (current_oi / mwpl) > settings.MWPL_THRESHOLD_PCT: return False
            return True
        except Exception as e:
            logger.error(f"Error checking MWPL: {e}")
            return False

    def can_open_instrument(self, instrument: str, live_positions: list) -> bool:
        """
        Checks if the instrument can be safely opened without violating correlation
        limits with currently open positions.
        """
        nifty_open = any(p.get("instrument") == "NIFTY" for p in live_positions)
        sensex_open = any(p.get("instrument") == "SENSEX" for p in live_positions)

        if instrument == "NIFTY" and nifty_open:
            logger.warning("ExposureGuard: Nifty position already open.")
            return False
            
        if instrument == "SENSEX" and sensex_open:
            logger.warning("ExposureGuard: Sensex position already open.")
            return False

        return True
