from typing import List, Dict
from loguru import logger
from nifty_option_bot.config.settings import settings

class InstrumentRouter:
    """
    Decides which instrument(s) to trade: Nifty only / Sensex only / both / neither.
    Applies the correlation guard limiting the second instrument to 50% size.
    Passes the correct instrument_spec to downstream logic.
    """
    
    def __init__(self):
        self.instruments = []
        if settings.NIFTY_ENABLED:
            self.instruments.append("NIFTY")
        if settings.SENSEX_ENABLED:
            self.instruments.append("SENSEX")

    def get_instrument_spec(self, instrument: str) -> Dict:
        """Returns the specific dimensions for the requested instrument."""
        if instrument.upper() == "NIFTY":
            return {
                "name": "NIFTY",
                "lot_size": settings.NIFTY_LOT_SIZE,
                "strike_gap": settings.NIFTY_STRIKE_GAP,
                "tick": settings.NIFTY_TICK_SIZE,
                "token": settings.NIFTY_INSTRUMENT_TOKEN,
                "expiry_day": settings.NIFTY_EXPIRY_DAY
            }
        elif instrument.upper() == "SENSEX":
            return {
                "name": "SENSEX",
                "lot_size": settings.SENSEX_LOT_SIZE,
                "strike_gap": settings.SENSEX_STRIKE_GAP,
                "tick": settings.SENSEX_TICK_SIZE,
                "token": settings.SENSEX_INSTRUMENT_TOKEN,
                "expiry_day": settings.SENSEX_EXPIRY_DAY
            }
        else:
            raise ValueError(f"Unknown instrument: {instrument}")

    def allocate_size_limits(self, selected_instruments: List[str]) -> Dict[str, float]:
        """
        Correlation guard logic:
        - First instrument gets full position size (1.0 default limit).
        - Second instrument capped at 50% size (0.5 correlation guard).
        """
        limits = {}
        for idx, instrument in enumerate(selected_instruments):
            if idx == 0:
                limits[instrument] = 1.0  # Full size
            else:
                logger.info(f"Applying correlation guard: Cap {instrument} at {settings.CORRELATION_GUARD_PCT*100}% max size.")
                limits[instrument] = settings.CORRELATION_GUARD_PCT
                
        return limits
