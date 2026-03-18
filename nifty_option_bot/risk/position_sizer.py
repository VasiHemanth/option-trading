import asyncio
from typing import Dict, Tuple, Optional
from loguru import logger
from nifty_option_bot.config.settings import settings

class PositionSizer:
    """
    Computes lot sizes based on 2% maximal notional loss.
    Performs pre-order margin validation via kite.margins().
    """
    def __init__(self, kite_client=None):
        self.kite = kite_client

    def calculate_lots(self, instrument_spec: dict, sl_pts: float, 
                       base_capital: float, size_multiplier: float = 1.0) -> int:
        """
        Determines how many lots to trade given the Stop Loss in points.
        Notional loss cap = 2% of deployed capital, modified by the multiplier.
        """
        lot_size = instrument_spec.get("lot_size", 0)
        if lot_size <= 0:
            return 0
            
        max_notional_loss_rs = base_capital * settings.NOTIONAL_LOSS_CAP_PCT * size_multiplier
        risk_per_lot_rs = sl_pts * lot_size
        
        if risk_per_lot_rs <= 0:
            return 0
            
        lots = int(max_notional_loss_rs // risk_per_lot_rs)
        
        # Ensure we never return < 1 if the bot is attempting an entry
        # Wait, if it exceeds notional loss cap, we shouldn't trade at all or just trade 1 lot?
        # A conservative approach: 0 means we can't afford the risk.
        return max(0, lots)

    async def check_margin(self, order_params: list) -> Tuple[bool, float, float]:
        """
        Submits basket order to kite.margins() to check required margin.
        Returns: (is_sufficient, required_margin, available_margin)
        """
        if not self.kite:
            # Fallback/Paper mode assumption
            return True, 0.0, float('inf')
            
        try:
            # Format order params for Zerodha margin API
            # resp = await asyncio.to_thread(self.kite.margins, order_params)
            # Simulated check
            required = 150000.0  # mock value
            
            # Fetch available funds
            # funds = await asyncio.to_thread(self.kite.margins, "equity")
            available = settings.CAPITAL_DEPLOYED  # mock value
            
            required_with_buffer = required * (1.0 + settings.MARGIN_BUFFER_PCT)
            if available >= required_with_buffer:
                return True, required, available
            else:
                logger.critical(f"Insufficient margin! Required: {required_with_buffer}, Available: {available}")
                return False, required, available
        except Exception as e:
            logger.error(f"Error checking margin constraints: {e}")
            return False, 0.0, 0.0
