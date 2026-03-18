from loguru import logger
from nifty_option_bot.config.settings import settings

class CompoundingEngine:
    """
    Manages the high-watermark model.
    Never resets on a loss week. Compounding only triggers when realised P&L
    pushes capital above the previous high watermark.
    """
    def __init__(self, initial_capital: float = settings.CAPITAL_DEPLOYED):
        self.current_capital = initial_capital
        self.high_watermark = initial_capital
        
    def execute_weekly_reset(self, realised_pnl: float, open_unrealised_pnl: float, active_positions: bool) -> float:
        """
        Runs at Monday 00:00 IST.
        Returns the baseline initial active P&L for the new week.
        """
        logger.info("Evaluating weekly reset conditions...")
        
        # Add realised_pnl to capital
        new_capital = self.current_capital + realised_pnl
        self.current_capital = new_capital
        
        if active_positions:
            logger.info("Positions are open at week boundary. Compounding deferred.")
            # Seed the new week's P&L tracker with that snapshot
            return open_unrealised_pnl
            
        if new_capital > self.high_watermark:
            logger.info(f"High Watermark Exceeded! Old: {self.high_watermark}, New: {new_capital}. Triggering Compounding.")
            self.high_watermark = new_capital
            # Re-calculate position sizing constraints globally based on new_capital
            # (In reality, other components would query this engine for `get_deployed_margin()`)
        else:
            logger.info(f"High Watermark Not Exceeded. HW: {self.high_watermark}, Capital: {new_capital}. Carry forward.")

        return 0.0

    def get_deployed_margin(self) -> float:
        """
        Returns the current high-watermark base for 1% target calculations.
        """
        return self.high_watermark
