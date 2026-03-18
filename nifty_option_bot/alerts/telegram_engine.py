import asyncio
import httpx
from loguru import logger
from nifty_option_bot.config.settings import settings

class TelegramEngine:
    """
    Primary notification channel.
    Sends critical alerts, entries, exits, and SL-M tracking.
    Can be expanded to listen for /confirm, /panic, /status.
    """
    def __init__(self, redis_client=None):
        self.bot_token = settings.TELEGRAM_BOT_TOKEN.get_secret_value()
        self.chat_id = settings.TELEGRAM_CHAT_ID.get_secret_value()
        self.redis = redis_client

    async def send_message(self, message: str, parse_mode: str = "HTML") -> bool:
        if not self.bot_token or not self.chat_id:
            logger.warning("Telegram credentials not configured. Skipping alert.")
            logger.debug(f"[TELEGRAM MOCK]: {message}")
            return False
            
        url = f"https://api.telegram.org/bot{self.bot_token}/sendMessage"
        payload = {
            "chat_id": self.chat_id,
            "text": message,
            "parse_mode": parse_mode
        }
        
        try:
            async with httpx.AsyncClient() as client:
                resp = await client.post(url, json=payload, timeout=10.0)
                resp.raise_for_status()
                return True
        except Exception as e:
            logger.error(f"Failed to send Telegram message: {e}")
            return False

    async def alert_entry(self, position_id: str, strategy_name: str, lots: int):
        await self.send_message(
            f"🟢 <b>NEW ENTRY</b>\n"
            f"Strategy: {strategy_name}\n"
            f"Lots: {lots}\n"
            f"ID: {position_id}"
        )

    async def alert_exit(self, position_id: str, pnl: float, reason: str):
        icon = "🔴" if pnl < 0 else "✅"
        await self.send_message(
            f"{icon} <b>POSITION CLOSED</b>\n"
            f"ID: {position_id}\n"
            f"P&L: ₹{pnl:.2f}\n"
            f"Reason: {reason}"
        )

    async def alert_circuit_breaker(self, loss_amount: float):
        await self.send_message(
            f"🚨 <b>CIRCUIT BREAKER TRIGGERED</b> 🚨\n"
            f"Intraday loss limit exceeded: ₹{loss_amount:.2f}\n"
            f"Trading HALTED."
        )

    async def alert_reconciliation_failure(self, details: str):
        await self.send_message(
            f"⚠️ <b>RECONCILIATION DISCREPANCY</b> ⚠️\n"
            f"{details}\n\n"
            f"Send /confirm to override and resume system."
        )
