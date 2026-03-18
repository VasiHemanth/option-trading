import json
from datetime import datetime
from loguru import logger

class PromptBuilder:
    """
    Assembles full JSON payloads for LLM interaction.
    """
    
    @staticmethod
    def build_entry_payload(direction: dict, vix: dict, chain: dict, greeks: dict,
                            expiry: dict, atr: dict, event: dict, spec: dict, 
                            week: dict, journal: list) -> str:
        payload = {
            "call_type": "entry",
            "timestamp": datetime.now().isoformat(),
            "direction": direction,
            "vix": vix,
            "option_chain": chain,
            "greeks": greeks,
            "expiry": expiry,
            "atr": atr,
            "calendar_event": event,
            "instrument_spec": spec,
            "week_state": week,
            "journal_context": journal
        }
        return json.dumps(payload)

    @staticmethod
    def build_repair_payload(original_trade: dict, live_pos: dict, expiry: dict, 
                             vix: dict, week: dict, limits: dict) -> str:
        payload = {
            "call_type": "repair",
            "timestamp": datetime.now().isoformat(),
            "original_trade": original_trade,
            "live_position": live_pos,
            "expiry": expiry,
            "vix": vix,
            "week_state": week,
            "adjustment_limits": limits
        }
        return json.dumps(payload)

    @staticmethod
    def build_exit_review_payload(open_pos: dict, greeks: dict, expiry: dict, 
                                  regime: str, vix: dict, week: dict, force_exit: bool = False) -> str:
        payload = {
            "call_type": "exit_review",
            "timestamp": datetime.now().isoformat(),
            "open_position": open_pos,
            "live_greeks": greeks,
            "expiry": expiry,
            "regime": regime,
            "vix": vix,
            "week_state": week
        }
        
        if force_exit:
            payload["force_exit_itm"] = True
            
        return json.dumps(payload)
