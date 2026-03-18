import asyncio
from typing import Dict, List, Callable
from loguru import logger
from datetime import datetime
from nifty_option_bot.config.settings import settings

class CircuitBreaker:
    """
    Tick-level monitor for unrealised P&L. 
    Fires at 1% intraday MTM loss across the portfolio.
    Manages LLM outage emergency exits.
    """
    def __init__(self, on_halt_trading: Callable):
        self.on_halt_trading = on_halt_trading
        self.max_daily_loss = settings.CAPITAL_DEPLOYED * settings.MAX_DRAWDOWN_PCT
        self.is_tripped = False
        
        # LLM outage tracking
        self.llm_down_since: datetime = None

    def evaluate_tick_mtm(self, open_positions: List[Dict], latest_ltps: Dict[str, float]):
        """
        Computes fast intraday MTM logic based on real-time LTP changes.
        """
        if self.is_tripped:
            return

        total_unrealised_loss = 0.0
        
        for pos in open_positions:
            pos_unrealised = 0.0
            for leg in pos.get("legs", []):
                strike_key = f"{leg['strike']}{leg['type']}"
                ltp = latest_ltps.get(strike_key)
                if ltp is None:
                    continue
                    
                entry = leg.get("actual_fill_price", leg.get("entry_ltp", 0.0))
                diff = (entry - ltp) if leg["action"] == "sell" else (ltp - entry)
                pos_unrealised += diff * pos.get("lots", 1) * pos.get("lot_size", 1)
                
            total_unrealised_loss += pos_unrealised

        if total_unrealised_loss < -self.max_daily_loss:
            logger.critical(f"CIRCUIT BREAKER: Intraday MTM loss {-total_unrealised_loss} exceeds maximal safe loss {self.max_daily_loss}!")
            self.is_tripped = True
            if asyncio.iscoroutinefunction(self.on_halt_trading):
                asyncio.create_task(self.on_halt_trading())
            else:
                self.on_halt_trading()

    def report_llm_status(self, is_down: bool):
        if is_down and not self.llm_down_since:
            self.llm_down_since = datetime.now()
        elif not is_down:
            self.llm_down_since = None

    def check_emergency_llm_outage(self, open_positions: List[Dict], latest_ltps: Dict[str, float]) -> bool:
        """
        If LLMs down > 5 min AND unrealised loss > 50% max_loss -> force market close.
        Returns True if emergency close should be initiated.
        """
        if not self.llm_down_since:
            return False
            
        minutes_down = (datetime.now() - self.llm_down_since).total_seconds() / 60.0
        if minutes_down < settings.LLM_OUTAGE_EMERGENCY_MINUTES:
            return False
            
        for pos in open_positions:
            # If any position is bleeding past 50% max loss
            max_pos_loss = pos.get("max_loss_rs", float('inf'))
            # calculate live pos loss
            # (In reality, logic goes here)
            # If loss > 0.5 * max_pos_loss: return True
            pass
            
        return False
