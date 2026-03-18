import asyncio
from typing import Dict, List
from loguru import logger
import uuid
from datetime import datetime

class ShadowPaperMode:
    """
    Runs in parallel with live execution to track the outcomes of actions
    the LLM decided NOT to take (e.g. tracking skipped setups, or alternative repairs).
    """
    def __init__(self, db_store=None):
        self.db = db_store
        
        # In-memory tracking lists, would be persisted to a shadow DB table
        self.rejected_trades = {}
        self.held_repairs = {}
        
    def track_rejected_trade(self, payload: Dict, llm_response: Dict):
        """
        Paper-executes an entry signal that the LLM decided to skip.
        Tracks what would have happened if it had executed.
        """
        if llm_response.get("action") == "enter":
            return
            
        strategy = llm_response.get("strategy_scores", [])
        if not strategy:
            return
            
        # Get the top scored strategy even if rejected
        top_strategy = strategy[0] if len(strategy) > 0 else None
        if not top_strategy:
            return
            
        trade_id = str(uuid.uuid4())
        logger.info(f"Shadow logging rejected trade {trade_id} based on top strategy: {top_strategy.get('name')}")
        
        self.rejected_trades[trade_id] = {
            "timestamp": datetime.now().isoformat(),
            "reason_for_skip": llm_response.get("reasoning"),
            "mock_strategy": top_strategy,
            "status": "TRACKING"
        }
        
    def track_held_repair(self, position_id: str, original_trade: Dict, 
                          live_pos: Dict, alternative_action: str):
        """
        Paper-executes the alternative repair action whenever the LLM chooses to hold.
        """
        logger.info(f"Shadow logger tracking alternative repair '{alternative_action}' for held position {position_id}.")
        
        if position_id not in self.held_repairs:
            self.held_repairs[position_id] = []
            
        self.held_repairs[position_id].append({
            "timestamp": datetime.now().isoformat(),
            "alternative_action": alternative_action,
            "status": "TRACKING"
        })

    def compute_selectivity_score(self) -> Dict[str, float]:
        """
        Computed weekly. Shows whether the LLM is too conservative,
        appropriately selective, or too aggressive based on the performance
        of the rejected trades.
        """
        # Logic: 
        # Evaluate all P&Ls of self.rejected_trades that hit target vs SL.
        # If rejected trades consistently made huge theoretical profits, the LLM is too conservative.
        
        logger.info("Computing weekly selectivity score...")
        return {
            "conservative_bias": 0.0,
            "aggressive_bias": 0.0,
            "overall_score": 0.5  # Neutral default
        }
