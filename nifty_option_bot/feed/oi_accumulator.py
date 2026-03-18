from typing import Dict, Optional
from datetime import datetime
from loguru import logger

class OIAccumulator:
    """
    Maintains a continuous real-time map of Open Interest and quotes per strike
    from KiteTicker as an independent warm fallback if the NSE API is down.
    """
    def __init__(self):
        # Mapping: instrument_token -> {"oi": int, "last_price": float, "timestamp": datetime}
        self.local_chain_data: Dict[int, dict] = {}

    def process_tick(self, token: int, tick: dict):
        """Update OI and price map with the latest tick data."""
        data = self.local_chain_data.get(token, {})
        updated = False
        
        if "oi" in tick and tick["oi"]:
            data["oi"] = tick["oi"]
            updated = True
            
        if "last_price" in tick and tick["last_price"]:
            data["last_price"] = tick["last_price"]
            updated = True
            
        if updated:
            ts = tick.get("exchange_timestamp") or tick.get("timestamp")
            if ts:
                data["timestamp"] = ts
            self.local_chain_data[token] = data

    def get_oi_for_token(self, token: int) -> Optional[int]:
        data = self.local_chain_data.get(token)
        if data:
            return data.get("oi")
        return None
        
    def get_ltp_for_token(self, token: int) -> Optional[float]:
        data = self.local_chain_data.get(token)
        if data:
            return data.get("last_price")
        return None
