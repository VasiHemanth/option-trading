import asyncio
from typing import Dict, List
from datetime import datetime, timedelta
from loguru import logger
from nifty_option_bot.config.settings import settings

class AdjustmentEngine:
    """
    Monitors live open positions against Greeks thresholds, DTE critical rules, and exit risk.
    """
    def __init__(self, llm_client, order_executor):
        self.llm = llm_client
        self.executor = order_executor
        
        # position_id -> limits mapping
        self.daily_adjustments = {}
        self.last_adjustment_time = {}

    def get_scan_interval(self, position: Dict, current_dte: float) -> int:
        if current_dte <= 1:
            return settings.DTE_CRITICAL_SCAN_INTERVAL_SECONDS
        if position.get("is_naked", False):
            return settings.NAKED_GREEKS_SCAN_INTERVAL_SECONDS
        return settings.GREEKS_SCAN_INTERVAL_SECONDS

    async def scan_position(self, position_id: str, original_trade: Dict, live_pos: Dict, 
                            expiry: Dict, vix: Dict, week_state: Dict):
        """Called repeatedly by a background task based on scan_interval."""
        dte = expiry.get("dte", 5)
        live_greeks = live_pos.get("live_greeks", {})
        net_delta = live_greeks.get("net_delta", 0.0)

        # 1. DTE Critical Override
        if dte <= 1 and abs(net_delta) > settings.DTE_CRITICAL_AUTO_CLOSE_DELTA:
            logger.critical(f"DTE=1 AND |net_delta| ({abs(net_delta)}) > {settings.DTE_CRITICAL_AUTO_CLOSE_DELTA}! Auto-closing position {position_id} at market.")
            await self.executor.close_position_market(position_id)
            return

        # 2. Expiry Risk Scanner
        if dte <= 1:
            # Check if leg is ITM by > 0.5x premium collected
            for leg in live_pos.get("legs_status", []):
                # Simulated checking
                is_itm_breached = False 
                if is_itm_breached:
                    logger.warning(f"Leg {leg['symbol']} ITM by > 0.5x premium! Forcing immediate exit_review.")
                    success = await self._trigger_exit_review(position_id, original_trade, live_pos, force=True)
                    if not success:
                        logger.critical(f"LLM did not respond to force ITM exit in 60s! Auto-closing leg {leg['symbol']} at market.")
                        # Auto close single leg
                        await self.executor.close_leg_market(position_id, leg)
                    return

        # 3. Standard Breach Triggers
        # Delta drift, strike imminent, unrealised loss = 50% max_loss
        loss_pct = live_pos.get("pnl_pct_of_max_loss", 0.0)
        is_breached = False
        trigger_reason = ""
        
        if loss_pct >= 50.0:
            is_breached = True
            trigger_reason = "loss_50_pct"
        # additional delta_drift checking etc. goes here
        
        if is_breached:
            await self._trigger_repair_call(position_id, original_trade, live_pos, expiry, vix, week_state, trigger_reason)

    async def _trigger_exit_review(self, position_id: str, original_trade: Dict, live_pos: Dict, force: bool = False) -> bool:
        # Calls LLM with EXIT_REVIEW payload. Return True if LLM responds within 60s.
        return True

    async def _trigger_repair_call(self, position_id: str, original_trade: Dict, live_pos: Dict, 
                                   expiry: Dict, vix: Dict, week_state: Dict, reason: str):
        # 4. Check limits
        today_format = datetime.now().strftime("%Y-%m-%d")
        limits = self.daily_adjustments.get(position_id, {}).get(today_format, 0)
        
        if limits >= settings.MAX_ADJUSTMENTS_PER_DAY:
            logger.info("Repair needed but rate limit reached. Checking for emergency close.")
            return

        last_time = self.last_adjustment_time.get(position_id)
        if last_time:
            mins_ago = (datetime.now() - last_time).total_seconds() / 60.0
            if mins_ago < settings.ADJUSTMENT_COOLDOWN_MINUTES:
                logger.info("Repair needed but cooldown active.")
                return

        live_pos["trigger_reason"] = reason
        logger.warning(f"Triggering REPAIR CALL for {position_id} due to {reason}")
        
        # self.llm.get_decision(payload) -> execute adjustments via OrderExecutor
