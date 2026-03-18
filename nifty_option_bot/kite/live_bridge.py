import asyncio
from typing import List, Callable
from loguru import logger
from kiteconnect import KiteTicker

from nifty_option_bot.config.settings import settings

class LiveTickerBridge:
    """
    Initializes and manages the live KiteTicker WebSocket connection.
    Routes arriving ticks to OIAccumulator, CandleAggregator, and CircuitBreaker.
    """
    def __init__(self, api_key: str, access_token: str):
        self.kws = KiteTicker(api_key, access_token)
        self.subscribed_tokens: List[int] = []
        
        # Injected Handlers
        self.on_tick_callbacks: List[Callable] = []

    def set_tokens(self, tokens: List[int]):
        """Sets the tokens to subscribe to upon connection."""
        self.subscribed_tokens = tokens

    def register_callback(self, handler: Callable):
        """Register callbacks for receiving tick data."""
        self.on_tick_callbacks.append(handler)

    def _on_ticks(self, ws, ticks):
        if not ticks:
            return
            
        # logger.debug(f"Received {len(ticks)} ticks.")
        # Broadcast the raw tick array to all registered handlers
        for handler in self.on_tick_callbacks:
            try:
                if asyncio.iscoroutinefunction(handler):
                    # Usually KiteTicker runs in a sync thread, need to dispatch to event loop
                    asyncio.run_coroutine_threadsafe(handler(ticks), asyncio.get_event_loop())
                else:
                    handler(ticks)
            except Exception as e:
                logger.error(f"Error in tick callback handler: {e}")

    def _on_connect(self, ws, response):
        logger.info(f"WebSocket Connected successfully. Subscribing to {len(self.subscribed_tokens)} tokens.")
        if self.subscribed_tokens:
            ws.subscribe(self.subscribed_tokens)
            ws.set_mode(ws.MODE_FULL, self.subscribed_tokens)

    def _on_close(self, ws, code, reason):
        logger.warning(f"WebSocket Closed. Code: {code}, Reason: {reason}")

    def _on_error(self, ws, code, reason):
        logger.error(f"WebSocket Error! Code: {code}, Reason: {reason}")

    def connect(self, run_in_background: bool = True):
        logger.info("Initializing KiteTicker bridge...")
        # Assign callbacks
        self.kws.on_ticks = self._on_ticks
        self.kws.on_connect = self._on_connect
        self.kws.on_close = self._on_close
        self.kws.on_error = self._on_error
        
        # Typically run in background thread for live systems
        # Thread handles websocket polling so it doesn't block async logic
        try:
            self.kws.connect(threaded=run_in_background)
        except Exception as e:
            logger.critical(f"Failed to connect KiteTicker: {e}")
