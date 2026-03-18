from typing import List, Dict
from loguru import logger

class PatternAnalyser:
    """
    Indexes historical trades by pattern tags to provide context for the LLM.
    Tags: regime + vix_zone + dte_range + strategy.
    """
    def __init__(self, db_store, memory_limit: int = 5):
        self.db = db_store
        self.memory_limit = memory_limit
        # In-memory index cache for quick retrieval during entry sequence
        # Map: tag_string -> List[Dict] (past trades)
        self.trade_index: Dict[str, List[Dict]] = {}
        
    def _create_tag(self, regime: str, vix_zone: str, dte: int, strategy: str) -> str:
        """Standardizes tags for grouping similar market contexts."""
        dte_range = "dte_4_plus" if dte >= 4 else f"dte_{int(dte)}"
        return f"{regime}_{vix_zone}_{dte_range}_{strategy}".lower()

    def index_trade(self, record: Dict):
        regime = record.get("regime_at_entry", "unknown")
        
        vix = record.get("vix_at_entry", 14.0)
        vix_zone = "low" if vix < 13 else ("high" if vix > 18 else "mid")
        
        dte = record.get("dte_at_entry", 5)
        strategy = record.get("strategy_name", "unknown")
        
        tag = self._create_tag(regime, vix_zone, dte, strategy)
        
        if tag not in self.trade_index:
            self.trade_index[tag] = []
            
        # Append abbreviated format for the LLM context
        context_record = {
            "date": record.get("entry_time", "")[:10],
            "strategy": strategy,
            "regime": regime,
            "vix_at_entry": vix,
            "rr_selected": record.get("rr_selected", "unknown"),
            "actual_pnl_rs": record.get("actual_pnl_rs", 0.0),
            "range_breached": False, # Would come from Evaluator
            "exit_reason": record.get("exit_reason", "unknown")
        }
        
        self.trade_index[tag].append(context_record)
        # Keep only the N most recent for this tag
        if len(self.trade_index[tag]) > self.memory_limit:
            self.trade_index[tag].pop(0)
            
        logger.debug(f"Indexed trade {record.get('position_id')} under tag {tag}")

    def get_similar_setups(self, regime: str, vix_zone: str, dte: int, strategy: str) -> List[Dict]:
        """Provides historical context to the LLM for a given setup."""
        tag = self._create_tag(regime, vix_zone, dte, strategy)
        return self.trade_index.get(tag, [])
