from typing import Dict, List, Optional
from loguru import logger
from nifty_option_bot.config.settings import settings

class VixStrikeEngine:
    """
    Computes dynamic strike distances and position sizing multipliers
    based on live VIX, IV rank, and IV crush events.
    """
    
    @staticmethod
    def get_initial_distance_estimate(atr_daily: float, vix_level: float) -> float:
        """
        First-pass filter estimate for strike selection:
        strike_distance_estimate = ATR_daily × (VIX / 14) × 0.5
        """
        return atr_daily * (vix_level / 14.0) * 0.5

    @staticmethod
    def calculate_crush_multiplier(crush_flag: bool, hours_away: Optional[float]) -> float:
        """
        IV CRUSH SIZING:
        When crush_flag=true AND calendar_event.hours_away < 8: 
        allow position_size_multiplier up to 1.25.
        """
        if crush_flag and hours_away is not None and hours_away < settings.CRUSH_HOURS_AWAY_THRESHOLD:
            return settings.CRUSH_MAX_SIZE_MULTIPLIER
        return 1.0

    @staticmethod
    def select_delta_targeted_strikes(option_chain: List[Dict], target_ce_delta: float = settings.DELTA_TARGET_CALL, 
                                      target_pe_delta: float = settings.DELTA_TARGET_PUT) -> Dict[str, Optional[Dict]]:
        """
        Final strike selection uses delta targeting, not equal distance from spot 
        to account for persistent put skew.
        """
        best_ce = None
        best_ce_diff = float("inf")
        
        best_pe = None
        best_pe_diff = float("inf")
        
        for option in option_chain:
            opt_type = option.get("type", "").upper()
            delta = option.get("delta", 0.0)
            
            if opt_type == "CE":
                diff = abs(abs(delta) - abs(target_ce_delta))
                if diff < best_ce_diff:
                    best_ce_diff = diff
                    best_ce = option
            elif opt_type == "PE":
                diff = abs(abs(delta) - abs(target_pe_delta))
                if diff < best_pe_diff:
                    best_pe_diff = diff
                    best_pe = option
                    
        return {
            "CE": best_ce,
            "PE": best_pe
        }
