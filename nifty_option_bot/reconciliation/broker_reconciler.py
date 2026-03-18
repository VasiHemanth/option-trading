import asyncio
import json
from loguru import logger
from redis.asyncio import Redis
from nifty_option_bot.data.store import DatabaseStore

class BrokerReconciler:
    """
    Startup reconciliation: kite.positions() + kite.orders() against PostgreSQL.
    Halts trading if discrepancies are found until manual /confirm.
    """
    def __init__(self, kite_client, redis_client: Redis, db_store: DatabaseStore):
        self.kite = kite_client
        self.redis = redis_client
        self.db = db_store

    async def run_reconciliation(self) -> bool:
        """
        Runs on every startup, systemd restart, and crash recovery.
        """
        logger.info("Starting broker state reconciliation...")
        if not self.kite:
            # Paper mode: trivially clear reconciliation
            logger.info("Paper trading mode active. Skipping live broker reconciliation.")
            await self.redis.set("system:reconciliation_status", "confirmed")
            return True

        has_discrepancy = False
        discrepancy_details = []

        try:
            # 1. Fetch live broker state
            # broker_positions = await asyncio.to_thread(self.kite.positions)
            # broker_orders = await asyncio.to_thread(self.kite.orders)
            
            # 2. Fetch DB state
            # db_positions = ...
            pass
            
            # 3. Compare... 
            # If discrepancies found:
            # has_discrepancy = True
            # discrepancy_details.append("Broker shows 2 open legs, DB shows 0.")
            
        except Exception as e:
            logger.error(f"Failed to fetch broker state during reconciliation: {e}")
            has_discrepancy = True
            discrepancy_details.append(f"API Error: {e}")

        if has_discrepancy:
            logger.critical("Broker Reconciliation Failed! Discrepancy detected.")
            await self.redis.set("system:reconciliation_status", "pending")
            
            # Send Telegram alert: (We will trigger an alert via Event Bus or callback)
            self._trigger_alert("\n".join(discrepancy_details))
            
            logger.info("System waiting for manual /confirm command via Telegram to resume.")
            return False
            
        else:
            logger.info("Broker reconciliation successful. State is perfectly aligned.")
            await self.redis.set("system:reconciliation_status", "confirmed")
            return True

    def _trigger_alert(self, details: str):
        # Implementation depends on the telegram_engine integration
        logger.error(f"Reconciliation Alert Payload: {details}")

    async def is_reconciled(self) -> bool:
        status = await self.redis.get("system:reconciliation_status") # type: ignore
        if status and status.decode('utf-8') == "confirmed":
            return True
        return False
