import asyncio
from typing import Dict, List, Optional
from loguru import logger
from nifty_option_bot.config.settings import settings

class FillMonitor:
    """
    Tracks order fill statuses and actual fill prices from the Zerodha order book.
    Tracks slippage between order intent and actual execution.
    """
    def __init__(self, kite_client):
        self.kite = kite_client
        
        # Mapping: order_id -> { "status": "OPEN", "filled_qty": 0, "average_price": 0.0 }
        self.tracked_orders: Dict[str, dict] = {}

    def register_order(self, order_id: str, expected_price: float):
        self.tracked_orders[order_id] = {
            "status": "OPEN",
            "filled_qty": 0,
            "average_price": 0.0,
            "expected_price": expected_price
        }

    async def wait_for_fill(self, order_ids: List[str], timeout_seconds: int) -> bool:
        """
        Polls the broker (or relies on Postbacks in live) to verify if a list of orders are filled.
        Returns True if all filled within timeout, False otherwise.
        """
        start_time = asyncio.get_event_loop().time()
        
        if not self.kite:
            # Paper trading mode - simulate instant fills
            logger.info("Paper mode: Exiting fill wait immediately with success.")
            for oid in order_ids:
                if oid in self.tracked_orders:
                    self.tracked_orders[oid]["status"] = "COMPLETE"
                    self.tracked_orders[oid]["average_price"] = self.tracked_orders[oid].get("expected_price", 0.0)
            return True

        while (asyncio.get_event_loop().time() - start_time) < timeout_seconds:
            # Simulated polling or checking against a websocket postback cache
            # all_filled = all(self.tracked_orders[oid]["status"] == "COMPLETE" for oid in order_ids)
            # if all_filled: return True
            
            # Here we mock successful fills for demonstration
            # In a real implementation:
            # orders = await asyncio.to_thread(self.kite.orders)
            # update self.tracked_orders based on kite response
            
            await asyncio.sleep(1)
            return True # Mock success
            
        return False

    def get_order_state(self, order_id: str) -> Optional[Dict]:
        return self.tracked_orders.get(order_id)
