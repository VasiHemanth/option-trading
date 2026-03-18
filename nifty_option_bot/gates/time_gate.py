from datetime import datetime
from zoneinfo import ZoneInfo
from loguru import logger
from nifty_option_bot.config.settings import settings

def is_valid_entry_window() -> bool:
    """
    Validates if current time is within the allowed entry window:
    09:45 IST to 14:30 IST only.
    """
    tz = ZoneInfo("Asia/Kolkata")
    now = datetime.now(tz).time()
    
    if now < settings.ENTRY_WINDOW_START:
        logger.debug(f"Time Gate closed: {now} is before {settings.ENTRY_WINDOW_START} (morning noise).")
        return False
        
    if now > settings.ENTRY_WINDOW_END:
        logger.debug(f"Time Gate closed: {now} is after {settings.ENTRY_WINDOW_END} (EOD noise).")
        return False
        
    return True
