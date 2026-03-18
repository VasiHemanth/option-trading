import asyncio
import pandas as pd
from loguru import logger
from typing import Dict, Optional, List
from datetime import datetime

class InstrumentRegistry:
    """
    Downloads the daily master instrument list.
    Translates semantic strikes ('Nifty 22000 CE') into exact Zerodha instrument tokens
    and trading symbols ('NFO:NIFTY24DEC22000CE').
    """
    def __init__(self, kite_client):
        self.kite = kite_client
        self.instruments_df: Optional[pd.DataFrame] = None
        self.last_update: Optional[datetime] = None

    async def update_registry(self):
        """Fetches the latest instrument list from Zerodha and loads it into a DataFrame."""
        logger.info("Downloading daily instrument master list...")
        if not self.kite:
            logger.warning("Paper mode: Skipping instrument download.")
            return

        try:
            # list_of_dicts = await asyncio.to_thread(self.kite.instruments, "NFO")
            # For demonstration, mocking an empty list
            list_of_dicts = []
            
            self.instruments_df = pd.DataFrame(list_of_dicts)
            self.last_update = datetime.now()
            logger.info("Instrument master list updated successfully.")
        except Exception as e:
            logger.error(f"Failed to fetch instrument list: {e}")

    def get_token(self, instrument_name: str, strike: float, opt_type: str, expiry_str: str) -> Optional[int]:
        """
        Finds the specific instrument token.
        E.g. NIFTY, 24000, CE, '2025-02-27'
        """
        if self.instruments_df is None or self.instruments_df.empty:
            return None
            
        try:
            mask = (
                (self.instruments_df['name'] == instrument_name) &
                (self.instruments_df['strike'] == strike) &
                (self.instruments_df['instrument_type'] == opt_type) &
                (self.instruments_df['expiry'].astype(str) == expiry_str)
            )
            result = self.instruments_df[mask]
            
            if not result.empty:
                return int(result.iloc[0]['instrument_token'])
        except Exception as e:
            logger.error(f"Error filtering instrument registry: {e}")
            
        return None

    def get_trading_symbol(self, instrument_token: int) -> Optional[str]:
        if self.instruments_df is None or self.instruments_df.empty:
            return None
            
        mask = self.instruments_df['instrument_token'] == instrument_token
        result = self.instruments_df[mask]
        
        if not result.empty:
            return result.iloc[0]['tradingsymbol']
            
        return None
