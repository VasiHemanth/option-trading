from typing import Dict, Callable, Optional
from datetime import datetime
from zoneinfo import ZoneInfo
from loguru import logger

class CandleAggregator:
    """
    Builds valid 5-minute OHLCV candles from the real-time KiteTicker tick stream.
    Emits completed candles via a callback.
    """
    def __init__(self, on_candle_complete: Callable):
        self.tz = ZoneInfo("Asia/Kolkata")
        self.on_candle_complete = on_candle_complete
        
        # Mapping: instrument_token -> current candle state
        self.current_candles: Dict[int, dict] = {}
        # Stores current 5-min interval start time per token
        self.current_intervals: Dict[int, datetime] = {}
        
    def process_tick(self, token: int, tick: dict):
        """Update the 5-minute candle in progress, and emit if a new interval starts."""
        ts = tick.get("exchange_timestamp") or tick.get("timestamp")
        price = tick.get("last_price")
        volume = tick.get("last_traded_quantity", 0)
        oi = tick.get("oi", 0)
        
        if not ts or price is None:
            return
            
        # Ensure IST timezone
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=self.tz)
        else:
            ts = ts.astimezone(self.tz)
            
        interval_start = ts.replace(minute=(ts.minute // 5) * 5, second=0, microsecond=0)
        
        # Check if we crossed into a new 5-minute block
        if token not in self.current_intervals or interval_start > self.current_intervals[token]:
            # Emit completed candle
            if token in self.current_candles:
                completed_candle = self.current_candles[token]
                logger.debug(f"Candle closed for {token} at {completed_candle['timestamp']}")
                try:
                    self.on_candle_complete(completed_candle)
                except Exception as e:
                    logger.error(f"Error emitting completed candle: {e}")
                
            # Initialize new candle
            self.current_intervals[token] = interval_start
            self.current_candles[token] = {
                "instrument_token": token,
                "timestamp": interval_start,
                "open": price,
                "high": price,
                "low": price,
                "close": price,
                "volume": volume,
                "oi": oi
            }
        else:
            # Update currently accumulating candle
            candle = self.current_candles[token]
            candle["high"] = max(candle["high"], price)
            candle["low"] = min(candle["low"], price)
            candle["close"] = price
            candle["volume"] += volume
            if oi:  # Only update if non-zero
                candle["oi"] = oi
