from typing import Dict, Tuple

def resolve_conflict(p1_signal: str, p1_conf: float, p2_signal: str, p2_conf: float) -> Tuple[str, float, str]:
    """
    Resolves conflicts between Path 1 (Indicators) and Path 2 (Price Action).
    Returns (resolved_signal, avg_confidence, conflict_tag).
    
    Rules:
    - P1 neutral AND P2 neutral -> signal="neutral", tag="both_neutral"
    - P1 and P2 agree directionally -> signal=direction, tag="directional_agree"
    - P1 and P2 disagree -> signal="suppress", tag="conflict"
    """
    avg_conf = (p1_conf + p2_conf) / 2.0
    
    if p1_signal == "neutral" and p2_signal == "neutral":
        return "neutral", avg_conf, "both_neutral"
        
    if p1_signal == p2_signal:
        return p1_signal, avg_conf, "directional_agree"
        
    if (p1_signal == "neutral" and p2_signal in ["bullish", "bearish"]) or \
       (p2_signal == "neutral" and p1_signal in ["bullish", "bearish"]):
        # One neutral, one directional -> Take the directional bias but note weak agreement (or just suppress)
        # Prompt says: "P1 and P2 disagree -> SUPPRESS". Neutral vs Directional is a disagreement.
        pass

    return "suppress", avg_conf, "conflict"
