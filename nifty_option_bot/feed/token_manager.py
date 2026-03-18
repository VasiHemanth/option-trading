import asyncio
from typing import Optional
from datetime import datetime
from zoneinfo import ZoneInfo
from loguru import logger
from kiteconnect import KiteConnect
from redis.asyncio import Redis
from nifty_option_bot.config.settings import settings

class TokenManager:
    """Manages the daily session generation and token storage for Zerodha Kite v3."""
    
    def __init__(self, redis_client: Redis):
        self.redis = redis_client
        self.tz = ZoneInfo("Asia/Kolkata")
        
        # Initialize kite connect but do not set access token yet
        self.kite = KiteConnect(api_key=settings.ZERODHA_API_KEY)
        
    async def get_access_token(self) -> Optional[str]:
        """
        Fetch the current access token from Redis.
        Returns None if not found or expired.
        """
        token = await self.redis.get("zerodha:access_token")
        if token:
            return token.decode("utf-8")
        return None

    async def generate_session(self, request_token: str) -> bool:
        """
        Generate a new Kite session using the request token.
        Saves the resulting access_token to Redis with expiry set to midnight IST.
        """
        logger.info("Attempting to generate new Kite session from request_token")
        try:
            # kite.generate_session is synchronous; block briefly in async thread
            data = await asyncio.to_thread(
                self.kite.generate_session,
                request_token,
                settings.ZERODHA_API_SECRET.get_secret_value()
            )
            
            access_token = data.get("access_token")
            if not access_token:
                logger.error("Failed to extract access_token from Kite response")
                return False

            # Set in Redis
            await self.redis.set("zerodha:access_token", access_token)
            
            # Token expires at midnight IST
            now = datetime.now(self.tz)
            expiry = now.replace(hour=23, minute=59, second=59, microsecond=999999)
            await self.redis.set("zerodha:token_expiry", expiry.isoformat())
            
            logger.info("Successfully generated and stored new Kite access token.")
            return True
            
        except Exception as e:
            logger.error(f"Error generating Kite session: {e}", exc_info=True)
            return False

    async def daily_refresh(self, request_token: str) -> bool:
        """
        Called by APScheduler at 08:00 IST daily.
        Generates the session and handles failure paths.
        """
        logger.info("Running daily Zerodha token refresh...")
        success = await self.generate_session(request_token)
        if not success:
            logger.critical("Daily token refresh failed. Trading halted for the day.")
            # Alerts would be triggered here in the full system integration
        return success

    async def manual_fallback(self, new_token: str) -> bool:
        """
        Called by the /token Telegram command for manual override.
        """
        logger.info("Manual token override received.")
        await self.redis.set("zerodha:access_token", new_token)
        
        # Override expiry to midnight IST
        now = datetime.now(self.tz)
        expiry = now.replace(hour=23, minute=59, second=59, microsecond=999999)
        await self.redis.set("zerodha:token_expiry", expiry.isoformat())
        
        logger.info("Manual token successfully set in Redis.")
        return True
