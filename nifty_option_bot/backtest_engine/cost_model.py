from loguru import logger
from nifty_option_bot.config.settings import settings

class CostModel:
    """
    Calculates execution overheads (Brokerage, STT, Exchange Turnover, Stamp Duty, GST).
    Uses a flat ₹50 per leg abstraction as requested for simplicity.
    """
    
    @staticmethod
    def calculate_trade_cost(num_legs: int, lots: int) -> float:
        """
        Deducts ₹50 flat per filled leg.
        Note: The 50 INR typically covers (20 Brokerage) + (18% GST on brokerage)
        + STT + Exchange Transaction charges per order execution.
        """
        cost_per_leg = 50.0  # From prompt requirements
        total_transactions = num_legs
        
        # Depending on specific bot rules, if cost relates to lot count it can scale
        # Here we scale purely by legs * generic cost
        total_cost_rs = total_transactions * cost_per_leg
        
        return total_cost_rs

    @staticmethod
    def apply_costs_to_pnl(gross_pnl_rs: float, entry_legs: int, exit_legs: int, lots: int) -> float:
        """
        Calculates Net P&L by deducting entry and exit costs.
        """
        entry_cost = CostModel.calculate_trade_cost(entry_legs, lots)
        exit_cost = CostModel.calculate_trade_cost(exit_legs, lots)
        
        net_pnl = gross_pnl_rs - (entry_cost + exit_cost)
        return round(net_pnl, 2)
