import asyncio
from typing import Dict, List, Any
from datetime import datetime
from loguru import logger
from nifty_option_bot.data.store import DatabaseStore

class TradeJournal:
    """
    Manages complete lifecycle records of executed trades, 
    persisted to PostgreSQL.
    Records strategy logic, entry greeks, actual slippage, and P&L.
    """
    def __init__(self, db_store: DatabaseStore):
        self.db = db_store
        
        # In-memory buffer for the current session, usually persisted to DB on entry/exit.
        self.live_records: Dict[str, dict] = {}

    def log_entry(self, position_id: str, entry_decision: Dict, actual_fills: List[Dict]):
        """Logs the initial entry to the journal and DB."""
        strategy = entry_decision.get("strategy", {})
        risk = entry_decision.get("risk", {})
        greeks = entry_decision.get("greeks_at_entry", {})
        
        record = {
            "position_id": position_id,
            "status": "OPEN",
            "strategy_name": strategy.get("name"),
            "category": strategy.get("category"),
            "instrument": strategy.get("instrument", "NIFTY").upper(),
            "lot_size": strategy.get("lot_size", 65),
            "lots_traded": strategy.get("lots", 1),
            "entry_time": datetime.now().isoformat(),
            "legs": actual_fills,
            "entry_greeks": greeks,
            "rr_selected": risk.get("rr_selected"),
            "vix_at_entry": entry_decision.get("vix", {}).get("level"),
            "iv_rank_at_entry": entry_decision.get("vix", {}).get("iv_rank_pct"),
            "regime_at_entry": entry_decision.get("direction", {}).get("regime"),
            "dte_at_entry": entry_decision.get("expiry", {}).get("dte"),
            "journal_pattern_cited": entry_decision.get("journal_pattern_cited"),
            "adjustments": []
        }
        
        self.live_records[position_id] = record
        logger.info(f"Journaled entry for position {position_id} ({record['strategy_name']}).")
        # In production: async with self.db.get_session() as session -> insert record

    def log_adjustment(self, position_id: str, repair_action: str, new_fills: List[Dict]):
        if position_id in self.live_records:
            self.live_records[position_id]["adjustments"].append({
                "timestamp": datetime.now().isoformat(),
                "action": repair_action,
                "new_legs": new_fills
            })
            logger.info(f"Journaled adjustment '{repair_action}' for position {position_id}.")

    def log_exit(self, position_id: str, exit_reason: str, exit_premium: float, 
                 actual_pnl_rs: float, predicted_pnl_rs: float):
        if position_id in self.live_records:
            record = self.live_records[position_id]
            record["status"] = "CLOSED"
            record["exit_time"] = datetime.now().isoformat()
            record["exit_reason"] = exit_reason
            record["exit_premium"] = exit_premium
            record["actual_pnl_rs"] = actual_pnl_rs
            record["predicted_pnl_rs"] = predicted_pnl_rs
            
            error = abs(actual_pnl_rs - predicted_pnl_rs)
            accuracy_pct = 100.0 - (error / max(abs(predicted_pnl_rs), 1.0) * 100.0)
            record["pnl_accuracy_pct"] = max(0.0, min(100.0, accuracy_pct))
            
            logger.info(f"Journaled exit for position {position_id} ({exit_reason}). Actual P&L: ₹{actual_pnl_rs:.2f}.")
            # In production: async with self.db.get_session() as session -> update record
