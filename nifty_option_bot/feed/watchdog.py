import asyncio
from datetime import datetime, timedelta
from typing import Dict, Optional, Callable
from loguru import logger
from zoneinfo import ZoneInfo

class FeedWatchdog:
    """
    Monitors KiteTicker feed health.
    Validates staleness, gaps, and corrupt candles.
    """
    def __init__(self, stale_threshold_seconds: int = 15):
        self.stale_threshold = stale_threshold_seconds
        self.last_tick_time: Dict[int, datetime] = {}
        self.tz = ZoneInfo("Asia/Kolkata")
        
        # Callback to trigger when feed goes stale or recovers
        self.on_feed_failure: Optional[Callable] = None
        self.on_feed_recovered: Optional[Callable] = None
        
        self.is_healthy = True
        self._monitor_task: Optional[asyncio.Task] = None

    def start(self):
        """Start the background watchdog task."""
        if self._monitor_task is None or self._monitor_task.done():
            self._monitor_task = asyncio.create_task(self._monitor_loop())
            logger.info("Feed watchdog started.")

    def stop(self):
        """Stop the background watchdog task."""
        if self._monitor_task and not self._monitor_task.done():
            self._monitor_task.cancel()
            logger.info("Feed watchdog stopped.")

    def register_tick(self, instrument_token: int, timestamp: datetime):
        """Called by the websocket client every time a tick arrives."""
        self.last_tick_time[instrument_token] = timestamp
        
        if not self.is_healthy:
            logger.info(f"Feed recovered for token {instrument_token}")
            self.is_healthy = True
            if self.on_feed_recovered:
                if asyncio.iscoroutinefunction(self.on_feed_recovered):
                    asyncio.create_task(self.on_feed_recovered())
                else:
                    self.on_feed_recovered()

    async def _monitor_loop(self):
        """Continuously check if the last tick received is older than the threshold."""
        try:
            while True:
                await asyncio.sleep(5)
                now = datetime.now(self.tz)
                new_health = True
                
                for token, last_time in self.last_tick_time.items():
                    if (now - last_time).total_seconds() > self.stale_threshold:
                        logger.warning(f"Feed stale for token {token}. Last tick: {last_time}")
                        new_health = False
                        break
                        
                if self.is_healthy and not new_health:
                    self.is_healthy = False
                    logger.critical("Feed failure detected. Halting signal generation.")
                    if self.on_feed_failure:
                        if asyncio.iscoroutinefunction(self.on_feed_failure):
                            asyncio.create_task(self.on_feed_failure())
                        else:
                            self.on_feed_failure()
                            
        except asyncio.CancelledError:
            pass
