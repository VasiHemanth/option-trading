import asyncio
from datetime import datetime
from typing import Dict, Callable
from loguru import logger
from redis.asyncio import Redis
from nifty_option_bot.config.settings import settings

class HeartbeatMonitor:
    """
    Triggers routine LLM EXIT REVIEW calls every 30 minutes for open positions.
    When DTE <= 1, heartbeat interval speeds up to 10 minutes.
    Manages the Redis ACTION LOCK to prevent race conditions with AdjustmentEngine.
    """
    def __init__(self, redis_client: Redis, trigger_review_callback: Callable):
        self.redis = redis_client
        self.trigger_review = trigger_review_callback

    async def get_heartbeat_interval(self, current_dte: float) -> int:
        if current_dte <= 1:
            return settings.DTE_CRITICAL_HEARTBEAT_MINUTES * 60
        return settings.HEARTBEAT_INTERVAL_MINUTES * 60

    async def acquire_lock(self, position_id: str) -> bool:
        """
        Set action lock in Redis to prevent multiple LLM decisions simultaneously.
        """
        lock_key = f"pos_lock:{position_id}"
        # setnx returns True if key was set, False if it already existed
        acquired = await self.redis.setnx(lock_key, "locked")
        if acquired:
            await self.redis.expire(lock_key, settings.POSITION_ACTION_LOCK_TTL_SECONDS)
            return True
        return False

    async def release_lock(self, position_id: str):
        await self.redis.delete(f"pos_lock:{position_id}")

    async def execute_heartbeat(self, position_id: str, pos_data: Dict):
        """
        Timer callback triggered when it's time for an exit review.
        """
        logger.info(f"Heartbeat monitor initiating EXIT REVIEW for {position_id}")
        
        # Acquire lock
        if await self.acquire_lock(position_id):
            try:
                # Call LLM via the engine callback
                await self.trigger_review(position_id, pos_data)
            except Exception as e:
                logger.error(f"Error in heartbeat review: {e}")
            finally:
                # Release lock once execution completes
                await self.release_lock(position_id)
        else:
            logger.info(f"Position {position_id} is currently locked by another process (likely AdjustmentEngine). Heartbeat queued/skipped.")
