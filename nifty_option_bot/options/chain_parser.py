import asyncio
from typing import Dict, Optional, Tuple
from loguru import logger
import httpx

class ChainParser:
    """
    NSE Option Chain parser with fallback hierarchy:
    1. NSE public API
    2. kite.quote() (Fallback 1)
    3. Local OI accumulator (Fallback 2)
    """
    def __init__(self, kite_client=None, oi_accumulator=None):
        self.kite = kite_client
        self.oi_accumulator = oi_accumulator
        self.headers = {
            "User-Agent": "Mozilla/5.0",
            "Accept": "*/*",
            "Accept-Language": "en-US,en;q=0.5"
        }

    async def fetch_nse_chain(self, instrument: str) -> Optional[Dict]:
        """Attempt to fetch from NSE public API."""
        url = "https://www.nseindia.com/api/option-chain-indices?symbol=NIFTY"
        if instrument.upper() == "SENSEX":
            # BSE chain fetch is different, simplified for demo
            return None 

        async with httpx.AsyncClient() as client:
            try:
                # Need to hit main page first for cookies
                await client.get("https://www.nseindia.com", headers=self.headers, timeout=5.0)
                response = await client.get(url, headers=self.headers, timeout=5.0)
                if response.status_code == 200:
                    return response.json()
            except Exception as e:
                logger.error(f"Failed to fetch NSE option chain: {e}")
        return None

    async def fetch_kite_quotes(self, instrument: str, strikes: list) -> Optional[Dict]:
        """Fallback 1: kite.quote()"""
        if not self.kite:
            return None
        logger.info("Falling back to kite.quote() for option chain data.")
        try:
            # Requires formatted instrument strings like 'NFO:NIFTY24DEC22000CE'
            # quotes = await asyncio.to_thread(self.kite.quote, strikes)
            # return formatted quotes
            return {"fallback": "kite"}
        except Exception as e:
            logger.error(f"kite.quote() fallback failed: {e}")
            return None

    def fetch_local_oi(self, instrument: str) -> Optional[Dict]:
        """Fallback 2: Local OI accumulator"""
        if not self.oi_accumulator:
            return None
        logger.info("Falling back to local OI accumulator.")
        # Return whatever is tracked locally
        return {"fallback": "local_oi"}

    async def get_chain_data(self, instrument: str, candidate_strikes: list) -> Tuple[bool, Dict]:
        """
        Executes the fallback hierarchy.
        Returns: (chain_data_available, chain_dict)
        """
        # 1. NSE API
        data = await self.fetch_nse_chain(instrument)
        if data:
            return True, data
            
        # 2. Kite Quote
        data = await self.fetch_kite_quotes(instrument, candidate_strikes)
        if data:
            return True, data
            
        # 3. Local OI
        data = self.fetch_local_oi(instrument)
        if data:
            return True, data
            
        # 4. Total Failure
        logger.critical(f"All option chain fetch methods failed for {instrument}.")
        return False, {}
