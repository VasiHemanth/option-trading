import pandas as pd
from typing import Dict
from loguru import logger
import numpy as np

class BacktestArena:
    """
    Evaluates Path 1 (Indicators) vs Path 2 (Price Action) to determine which is
    currently performing better on the range-bound probability metric.
    
    Metric: percentage of sessions where Nifty stayed within a 1 SD daily range.
    """
    def __init__(self):
        self.p1_score = 0.0
        self.p2_score = 0.0

    def evaluate_paths(self, df: pd.DataFrame, p1_signals: list, p2_signals: list) -> Dict[str, float]:
        """
        Calculates the range-bound predictive accuracy of each path over the historical dataset.
        For option selling, a "correct" neutral signal means the daily range stayed within 1 SD.
        """
        if len(df) == 0:
            return {"P1": 0.0, "P2": 0.0}
            
        # Calculate daily ranges and std dev
        daily_ranges = df["high"] - df["low"]
        std_dev = daily_ranges.std()
        
        # Determine for each day if it stayed within 1 SD
        range_bound_days = daily_ranges <= std_dev
        
        p1_correct = 0
        p2_correct = 0
        total_eval_days = len(p1_signals)
        
        for i in range(total_eval_days):
            is_range_bound = range_bound_days.iloc[i]
            
            # Predict range-bound if signal is neutral
            p1_pred_range = (p1_signals[i] == "neutral")
            p2_pred_range = (p2_signals[i] == "neutral")
            
            if p1_pred_range == is_range_bound:
                p1_correct += 1
            if p2_pred_range == is_range_bound:
                p2_correct += 1

        self.p1_score = p1_correct / total_eval_days if total_eval_days > 0 else 0
        self.p2_score = p2_correct / total_eval_days if total_eval_days > 0 else 0
        
        logger.info(f"Backtest Arena ranges score -> P1: {self.p1_score:.2%}, P2: {self.p2_score:.2%}")
        
        return {
            "P1": self.p1_score,
            "P2": self.p2_score
        }
