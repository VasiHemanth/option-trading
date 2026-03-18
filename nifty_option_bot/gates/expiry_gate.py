from datetime import datetime, time
from zoneinfo import ZoneInfo
from typing import Tuple
from loguru import logger

def check_expiry_gate(instrument: str) -> Tuple[bool, float, str]:
    """
    Evaluates instrument-specific expiry rules.
    Returns: (is_permitted, position_size_multiplier, expiry_week_status)
    """
    tz = ZoneInfo("Asia/Kolkata")
    now = datetime.now(tz)
    weekday = now.weekday()  # Mon=0, Tue=1, Wed=2, Thu=3, Fri=4, Sat=5, Sun=6
    time_now = now.time()
    
    # Nifty (Tuesday expiry)
    if instrument.upper() == "NIFTY":
        if weekday in [4, 0]:  # Friday, Monday
            return True, 1.0, "normal"
        elif weekday == 1:  # Tuesday
            if time_now < time(9, 45):
                return True, 0.5, "expiry_morning"
            else:
                return False, 0.0, "expiry_day_blocked"
        else:
            return True, 1.0, "normal"

    # Sensex (Thursday expiry)
    elif instrument.upper() == "SENSEX":
        if weekday in [0, 1]:  # Monday, Tuesday
            return True, 1.0, "normal"
        elif weekday == 2:  # Wednesday
            return True, 0.5, "pre_expiry"
        elif weekday == 3:  # Thursday
            return False, 0.0, "expiry_day_blocked"
        else:
            return True, 1.0, "normal"
            
    logger.warning(f"Unknown instrument provided to expiry gate: {instrument}")
    return False, 0.0, f"unknown_{instrument}"
