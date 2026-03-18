import pandas as pd
from datetime import datetime, timedelta
from typing import List, Optional
from loguru import logger

class ExpiryCalendar:
    """
    Generates synthetic expiry dates accounting for NSE trading holidays.
    Used exclusively by the Backtest Engine to correctly simulate DTE and rollovers.
    """
    def __init__(self, holidays: Optional[List[str]] = None):
        """
        holidays: list of 'YYYY-MM-DD' strings representing NSE holidays.
        """
        self.holidays = set(holidays) if holidays else set()

    def get_next_expiry(self, current_date: datetime, target_weekday: int) -> datetime:
        """
        Finds the next expiry day given a target weekday (e.g. 1 for Tuesday, 3 for Thursday).
        It shifts backwards if the target expiry day is a holiday.
        """
        days_ahead = target_weekday - current_date.weekday()
        if days_ahead <= 0: # Target day already happened this week
            days_ahead += 7
            
        target_expiry = current_date + timedelta(days=days_back_or_forward(days_ahead))
        
        # Shift backwards if the target day is a holiday
        while target_expiry.strftime("%Y-%m-%d") in self.holidays:
            target_expiry -= timedelta(days=1)
            
        return target_expiry

    def get_dte(self, current_date: datetime, expiry_date: datetime) -> int:
        """
        Calculates Days to Expiry strictly based on calendar days, ignoring
        intra-day time fractions (standard for basic option pricer logic).
        """
        delta = expiry_date.date() - current_date.date()
        return max(0, delta.days)

# Helper function
def days_back_or_forward(days: int) -> int:
    return days

