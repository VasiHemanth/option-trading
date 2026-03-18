from loguru import logger
from nifty_option_bot.config.settings import settings

class SlippageModel:
    """
    Applies fixed point slippage to simulated backtest executions.
    """
    
    @staticmethod
    def apply_entry_slippage(raw_premium: float, is_buy: bool) -> float:
        """
        Buying -> worse price is higher (+SLIPPAGE)
        Selling -> worse price is lower (-SLIPPAGE)
        """
        slippage = settings.BACKTEST_SLIPPAGE_POINTS
        return max(0.01, raw_premium + slippage if is_buy else raw_premium - slippage)
        
    @staticmethod
    def apply_exit_slippage(raw_premium: float, is_buy_to_cover: bool) -> float:
        """
        Buying to cover (closing a short leg) -> worse price is higher (+SLIPPAGE)
        Selling to close (closing a long leg) -> worse price is lower (-SLIPPAGE)
        """
        slippage = settings.BACKTEST_SLIPPAGE_POINTS
        return max(0.01, raw_premium + slippage if is_buy_to_cover else raw_premium - slippage)

    @staticmethod
    def apply_market_close_slippage(raw_premium: float, is_buy_to_cover: bool) -> float:
        """
        Simulates heavy slippage during circuit breaker or panic market exits.
        (Double slippage applied)
        """
        slippage = settings.BACKTEST_SLIPPAGE_POINTS * 2.0
        return max(0.01, raw_premium + slippage if is_buy_to_cover else raw_premium - slippage)
