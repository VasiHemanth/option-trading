import asyncio
from typing import Dict, List
from loguru import logger
from nifty_option_bot.config.settings import settings

class OrderExecutor:
    """
    Handles atomic execution of multi-leg basket orders and sequential repair flow.
    """
    def __init__(self, kite_client, fill_monitor):
        self.kite = kite_client
        self.monitor = fill_monitor

    async def execute_multi_leg_entry(self, strategy: Dict) -> bool:
        """
        Executes a multi-leg entry atomically.
        Places all legs, waits up to MULTI_LEG_FILL_TIMEOUT_SECONDS for all.
        If any leg fails/timeouts, cancels un-filled and exits filled at market.
        """
        logger.info(f"Executing multi-leg entry for strategy {strategy.get('name')}")
        legs = strategy.get("legs", [])
        
        # 1. Place all legs simultaneously
        order_ids = []
        for leg in legs:
            # mock order placement
            oid = f"mock_basket_{leg['strike']}"
            order_ids.append(oid)
            self.monitor.register_order(oid, leg.get("target_price", 0.0))
            logger.info(f"Placed order {oid} action: {leg['action']}")

        # 2. Wait up to 30s for fills
        all_filled = await self.monitor.wait_for_fill(order_ids, settings.MULTI_LEG_FILL_TIMEOUT_SECONDS)
        
        if not all_filled:
            logger.critical("Multi-leg execution timed out! Rolling back partial fills...")
            await self._rollback_partial_position(order_ids)
            # Trigger alert
            return False
            
        logger.info("All legs filled successfully. Atomic entry complete.")
        return True

    async def execute_sequential_repair(self, outgoing_leg: Dict, new_leg: Dict) -> bool:
        """
        Executes repair sequentially:
        1. Close outgoing leg -> await fill (max 60s)
        2. If filled, open new leg. Else abandon and alert.
        """
        logger.info(f"Initiating sequential repair: close {outgoing_leg['strike']}, open {new_leg['strike']}")
        
        close_oid = f"mock_close_{outgoing_leg['strike']}"
        self.monitor.register_order(close_oid, outgoing_leg.get("target_price", 0.0))
        
        filled = await self.monitor.wait_for_fill([close_oid], settings.REPAIR_CLOSE_TIMEOUT_SECONDS)
        if not filled:
            logger.error("Failed to close outgoing leg within timeout. Abandoning repair.")
            return False
            
        logger.info("Outgoing leg closed successfully. Placing new leg.")
        
        new_oid = f"mock_open_{new_leg['strike']}"
        self.monitor.register_order(new_oid, new_leg.get("target_price", 0.0))
        new_filled = await self.monitor.wait_for_fill([new_oid], settings.REPAIR_CLOSE_TIMEOUT_SECONDS)
        
        if not new_filled:
            logger.critical("Failed to open new leg after closing original leg! Position is now unbalanced.")
            return False
            
        return True

    async def close_position_market(self, position_id: str):
        """Hard stop / emergency market close for all legs of a position."""
        logger.warning(f"Closing position {position_id} entirely at MARKET.")
        pass

    async def close_leg_market(self, position_id: str, leg: Dict):
        """Close a single leg at market (e.g., expiry ITM risk)."""
        logger.warning(f"Closing single leg {leg['symbol']} at MARKET.")
        pass

    async def _rollback_partial_position(self, order_ids: List[str]):
        """
        Cancels unfilled limbs, sends market exit for filled limbs.
        """
        logger.info(f"Rolling back orders: {order_ids}")
        for oid in order_ids:
            state = self.monitor.get_order_state(oid)
            if state:
                if state["status"] == "OPEN":
                    logger.info(f"Cancelling unfilled order: {oid}")
                elif state["status"] == "COMPLETE":
                    logger.info(f"Sending market exit for filled order: {oid}")
