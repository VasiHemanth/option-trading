from typing import Dict, Any
from loguru import logger

class TradeEvaluator:
    """
    Evaluates completed trades to track range breach predictions, R:R accuracy, 
    and general strategy performance against predictions.
    """
    def __init__(self, db_store):
        self.db = db_store

    def evaluate_trade(self, record: Dict) -> Dict[str, Any]:
        """
        Calculates predicted vs actual metrics.
        Called after log_exit in TradeJournal.
        """
        actual_pnl = record.get("actual_pnl_rs", 0.0)
        predicted_pnl = record.get("predicted_pnl_rs", 0.0)
        
        # Did the actual price movement breach the underlying strategy's expected range?
        # Typically determined by comparing entry and exit underlying prices vs break-even.
        range_breached = False 
        
        # E.g., if neutral strategy and magnitude of P&L loss is > target decay:
        if "neutral" in record.get("category", "").lower() and actual_pnl < 0:
            range_breached = True

        rr_accuracy = True
        if predicted_pnl > 0 and actual_pnl < 0:
            rr_accuracy = False
            
        evaluation = {
            "position_id": record.get("position_id"),
            "range_breached": range_breached,
            "rr_accuracy": rr_accuracy,
            "pnl_diff_rs": actual_pnl - predicted_pnl,
            "is_win": actual_pnl > 0
        }
        logger.info(f"Trade Evaluation: {evaluation}")
        
        return evaluation
