from typing import Dict, List
from loguru import logger
from nifty_option_bot.config.settings import settings

class WeeklyTracker:
    """
    Tracks realised and unrealised P&L against the 1% weekly target.
    Handles slippage tracking and week states.
    Week states: hunting / target_hit / drawdown / paused / stop_week
    """
    def __init__(self):
        self.pnl_realised = 0.0
        self.pnl_unrealised = 0.0
        self.target_amount = settings.CAPITAL_DEPLOYED * settings.WEEKLY_TARGET_PCT
        self.status = "hunting"
        self.open_positions_count = 0
        
        # Slippage tracking
        self.total_slippage_pts = 0.0
        self.total_legs_filled = 0

    def update_realised_pnl(self, amount: float):
        self.pnl_realised += amount
        self._evaluate_state()

    def update_unrealised_pnl(self, amount: float):
        self.pnl_unrealised = amount
        self._evaluate_state()

    def add_slippage_record(self, expected_ltp: float, actual_fill: float, is_buy: bool):
        diff = (actual_fill - expected_ltp) if is_buy else (expected_ltp - actual_fill)
        self.total_slippage_pts += diff
        self.total_legs_filled += 1
        
        avg_slippage = self.total_slippage_pts / self.total_legs_filled
        if avg_slippage > settings.BACKTEST_SLIPPAGE_POINTS:
            logger.warning(f"High Average Slippage Alert: {avg_slippage:.2f} pts > {settings.BACKTEST_SLIPPAGE_POINTS}")

    def _evaluate_state(self):
        total_pnl = self.pnl_realised + self.pnl_unrealised
        drawdown_pct = -total_pnl / settings.CAPITAL_DEPLOYED if total_pnl < 0 else 0.0

        if drawdown_pct > settings.MAX_DRAWDOWN_PCT:
            logger.critical("Weekly drawdown threshold exceeded! Entering stop_week mode.")
            self.status = "stop_week"
            return
            
        if self.pnl_realised >= self.target_amount:
            self.status = "target_hit"
        else:
            if self.status != "paused":
                if drawdown_pct > 0.005:
                    self.status = "drawdown"
                else:
                    self.status = "hunting"

    def get_state(self) -> Dict:
        drawdown_pct = -1 * (self.pnl_realised + self.pnl_unrealised) / settings.CAPITAL_DEPLOYED if (self.pnl_realised + self.pnl_unrealised) < 0 else 0.0
        return {
            "target_amount": self.target_amount,
            "pnl_realised": self.pnl_realised,
            "pnl_remaining": max(0.0, self.target_amount - self.pnl_realised),
            "drawdown_pct": drawdown_pct * 100,  # as percentage
            "status": self.status,
            "open_positions": self.open_positions_count
        }
