from typing import Dict
from loguru import logger
from nifty_option_bot.config.settings import settings

class PathSelector:
    """
    Selects the active signal path dynamically based on edge thresholds.
    """
    def __init__(self, mode: str = "live"):
        self.active_path = "P1"  # Default on cold start
        self.mode = mode
        
        # Determine the dynamic threshold based on mode
        if self.mode == "backtest":
            self.edge_threshold = settings.BACKTEST_PATH_SWITCH_THRESHOLD_PCT
        else:
            self.edge_threshold = settings.LIVE_PATH_SWITCH_THRESHOLD_PCT

    def select_path(self, scores: Dict[str, float]) -> str:
        """
        Switches the active path ONLY if the competing path beats the current 
        active path by more than the defined edge threshold.
        """
        p1_score = scores.get("P1", 0.0)
        p2_score = scores.get("P2", 0.0)
        
        logger.info(f"Evaluating path transition. Current Active: {self.active_path}, Threshold: {self.edge_threshold:.2%}")
        logger.debug(f"Scores: {scores}")

        if self.active_path == "P1":
            if (p2_score - p1_score) > self.edge_threshold:
                logger.info(f"Switching active path to P2! Edge: {(p2_score - p1_score):.2%} beats threshold {self.edge_threshold:.2%}")
                self.active_path = "P2"
        else:
            if (p1_score - p2_score) > self.edge_threshold:
                logger.info(f"Switching active path to P1! Edge: {(p1_score - p2_score):.2%} beats threshold {self.edge_threshold:.2%}")
                self.active_path = "P1"
                
        return self.active_path
