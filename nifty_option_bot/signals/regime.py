import pandas as pd
import pandas_ta as ta
from loguru import logger

def classify_regime(df: pd.DataFrame) -> str:
    """
    Classifies the current market regime based on OHLCV data.
    Outputs one of: 'trend', 'range', 'volatile'.
    Uses: ATR ratio, Bollinger Band width, and ADX value.
    """
    if df is None or len(df) < 20:
        logger.warning("Insufficient data for regime classification. Defaulting to 'range'.")
        return "range"

    # Deep copy to avoid mutating the original dataframe during calculations
    data = df.copy()

    # Calculate indicators using pandas-ta
    data.ta.adx(length=14, append=True)
    data.ta.atr(length=14, append=True)
    data.ta.bbands(length=20, std=2, append=True)

    latest = data.iloc[-1]
    
    # Extract values safely
    adx_val = latest.get("ADX_14", 0.0)
    atr_val = latest.get("ATRr_14", 0.0)
    bb_width = latest.get("BBB_20_2.0", 0.0)  # Bollinger Bandwidth
    
    # Calculate historical averages for context
    avg_atr = data["ATRr_14"].mean()
    avg_bb_width = data["BBB_20_2.0"].mean()

    # Classification logic
    is_trending = adx_val > 25
    is_volatile = (atr_val > avg_atr * 1.5) or (bb_width > avg_bb_width * 1.5)

    if is_volatile:
        return "volatile"
    elif is_trending:
        return "trend"
    else:
        return "range"
