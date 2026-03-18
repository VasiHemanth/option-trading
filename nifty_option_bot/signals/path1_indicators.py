import pandas as pd
import pandas_ta as ta
from typing import Tuple
from loguru import logger

def analyze(df: pd.DataFrame) -> Tuple[str, float]:
    """
    Path 1: Indicator-based Signal Generator.
    Uses:
    - RSI(14): momentum bias (30/70)
    - Ichimoku Cloud: Tenkan, Kijun, Kumo
    - Support and Resistance
    
    Returns:
        (signal, confidence): e.g. ("bullish", 0.85)
    """
    if len(df) < 52:  # Ichimoku needs at least 52 periods for Senkou Span B
        return "neutral", 0.0

    data = df.copy()
    
    # 1. RSI
    data.ta.rsi(length=14, append=True)
    
    # 2. Ichimoku
    # Using pandas_ta ichimoku - returns tuple of DataFrames (df, hidden)
    ichimoku_dfs, _ = data.ta.ichimoku()
    if ichimoku_dfs is not None:
        data = pd.concat([data, ichimoku_dfs], axis=1)

    latest = data.iloc[-1]
    
    rsi_val = latest.get("RSI_14", 50.0)
    close_val = latest["close"]
    
    # Ichimoku columns from pandas_ta usually formatted like:
    # ISA_9 (Tenkan), ISB_26 (Kijun), ITS_9 (Tenkan-Sen), IKS_26 (Kijun-Sen)
    # Let's use simplified logic for the cloud baseline
    tenkan = latest.get("ITS_9", close_val)
    kijun = latest.get("IKS_26", close_val)
    senkou_a = latest.get("ISA_9", close_val)
    senkou_b = latest.get("ISB_26", close_val)
    
    bullish_score = 0.0
    bearish_score = 0.0

    # RSI Bias
    if rsi_val < 30:
        bullish_score += 0.3  # Oversold, potential bounce
    elif rsi_val > 70:
        bearish_score += 0.3  # Overbought, potential drop
    elif rsi_val > 55:
        bullish_score += 0.1
    elif rsi_val < 45:
        bearish_score += 0.1

    # Ichimoku bias
    if close_val > senkou_a and close_val > senkou_b:
        bullish_score += 0.4
    elif close_val < senkou_a and close_val < senkou_b:
        bearish_score += 0.4

    if tenkan > kijun:
        bullish_score += 0.3
    elif tenkan < kijun:
        bearish_score += 0.3

    # Resolve
    if bullish_score > bearish_score and bullish_score >= 0.5:
        return "bullish", min(bullish_score, 1.0)
    elif bearish_score > bullish_score and bearish_score >= 0.5:
        return "bearish", min(bearish_score, 1.0)
    else:
        return "neutral", 0.5
