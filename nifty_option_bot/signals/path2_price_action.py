import pandas as pd
from typing import Tuple
from loguru import logger

def analyze(df: pd.DataFrame) -> Tuple[str, float]:
    """
    Path 2: Price Action Signal Generator.
    Uses:
    - Candle patterns (engulfing, pin bar, doji)
    - Market Structure (BOS, CHoCH)
    - Order blocks / FVGs
    
    Returns:
        (signal, confidence): e.g. ("bearish", 0.85)
    """
    if len(df) < 5:
        return "neutral", 0.0

    # Simplified Price Action logic for demonstration
    # In a full production system, this would trace swing highs/lows
    # and identify Break of Structure (BOS) and Fair Value Gaps (FVG).

    latest_candle = df.iloc[-1]
    prev_candle = df.iloc[-2]

    # Engulfing Pattern Detection
    bullish_engulfing = (prev_candle["close"] < prev_candle["open"] and
                         latest_candle["close"] > latest_candle["open"] and
                         latest_candle["close"] > prev_candle["open"] and
                         latest_candle["open"] < prev_candle["close"])

    bearish_engulfing = (prev_candle["close"] > prev_candle["open"] and
                         latest_candle["close"] < latest_candle["open"] and
                         latest_candle["close"] < prev_candle["open"] and
                         latest_candle["open"] > prev_candle["close"])

    # Basic FVG Detection (3 candle structure)
    fvg_bullish = False
    fvg_bearish = False
    if len(df) >= 3:
        c1 = df.iloc[-3]
        c3 = latest_candle
        if c1["high"] < c3["low"]:
            fvg_bullish = True
        elif c1["low"] > c3["high"]:
            fvg_bearish = True

    bullish_score = 0.0
    bearish_score = 0.0

    if bullish_engulfing:
        bullish_score += 0.5
    if fvg_bullish:
        bullish_score += 0.4

    if bearish_engulfing:
        bearish_score += 0.5
    if fvg_bearish:
        bearish_score += 0.4

    if bullish_score > bearish_score and bullish_score >= 0.5:
        return "bullish", min(bullish_score, 1.0)
    elif bearish_score > bullish_score and bearish_score >= 0.5:
        return "bearish", min(bearish_score, 1.0)
    else:
        return "neutral", 0.5
