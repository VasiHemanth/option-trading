from pydantic import BaseModel, root_validator, ValidationError
from typing import List, Dict, Optional, Any
from loguru import logger

class StrategyDecision(BaseModel):
    name: str
    category: str
    cadence: str
    legs: List[dict]
    net_premium_pts: float
    max_profit_rs: float
    max_loss_rs: float
    lots: int
    lot_size: int
    is_naked: bool
    is_ratio: bool
    requires_futures_hedge: bool

class RiskRules(BaseModel):
    rr_selected: str
    rr_probability: float
    sl_premium: float
    target_premium: float
    position_size_multiplier: float
    naked_risk_rules_applied: bool
    notional_loss_cap: float
    margin_required_estimate_rs: float

class ExitPlan(BaseModel):
    target_premium: float
    sl_premium: float
    trail_condition: str
    hold_until: str
    heartbeat_interval_minutes: int
    crush_exit_after_event: bool

class EntryResponse(BaseModel):
    action: str
    strategy: Optional[StrategyDecision] = None
    strategy_selection: Optional[dict] = None
    risk: Optional[RiskRules] = None
    weekly_update: Optional[dict] = None
    greeks_at_entry: Optional[dict] = None
    exit_plan: Optional[ExitPlan] = None
    reasoning: Optional[str] = None
    journal_pattern_cited: Optional[str] = None
    rr_scores: Optional[dict] = None
    strategy_scores: Optional[List[dict]] = None
    
    @root_validator(pre=True)
    def check_entry_requirements(cls, values):
        if values.get("action") == "enter":
            assert values.get("strategy"), "Strategy missing for entry."
            assert values.get("risk"), "Risk rules missing for entry."
            assert values.get("exit_plan"), "Exit plan missing for entry."
        return values

class OutputValidator:
    """Validates the output dictionaries from the LLM based on Pydantic schemas."""
    
    @staticmethod
    def validate_entry(decision: dict) -> Optional[EntryResponse]:
        try:
            return EntryResponse(**decision)
        except ValidationError as e:
            logger.error(f"Entry validation failed: {e}")
            return None

    @staticmethod
    def validate_repair(decision: dict) -> bool:
        """In a real implementation, this would use a RepairResponse Pydantic model."""
        if "action" not in decision or "reasoning" not in decision:
            logger.error("Repair validation failed")
            return False
        return True

    @staticmethod
    def validate_exit_review(decision: dict) -> bool:
        """In a real implementation, this would use an ExitReviewResponse Pydantic model."""
        if "action" not in decision:
            logger.error("Exit review validation failed")
            return False
        return True
