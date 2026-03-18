from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field, SecretStr
from typing import Optional
from datetime import time

class Settings(BaseSettings):
    # Zerodha
    ZERODHA_API_KEY: str
    ZERODHA_API_SECRET: SecretStr
    ZERODHA_ACCESS_TOKEN: Optional[SecretStr] = None
    ZERODHA_REDIRECT_URL: str

    # LLM
    ANTHROPIC_API_KEY: SecretStr
    OPENAI_API_KEY: SecretStr
    LLM_TIMEOUT_SECONDS: int = 5
    LLM_PRIMARY: str = "claude"
    LLM_FALLBACK: str = "gpt4o"
    LLM_CALL_TEMPERATURE: float = 0.0
    ANTHROPIC_MODEL: str = "claude-sonnet-4-5-20251022"
    OPENAI_MODEL: str = "gpt-4o-2024-11-20"

    # Database
    POSTGRES_URL: str
    REDIS_URL: str

    # Alerts
    TELEGRAM_BOT_TOKEN: SecretStr
    TELEGRAM_CHAT_ID: str
    EMAIL_SMTP_HOST: str
    EMAIL_SMTP_PORT: int
    EMAIL_SMTP_USER: str
    EMAIL_SMTP_PASS: SecretStr
    EMAIL_RECIPIENT: str

    # Trading config
    CAPITAL_DEPLOYED: float = 500000.0
    WEEKLY_TARGET_PCT: float = 0.01
    MAX_DRAWDOWN_PCT: float = 0.01
    MAX_ADJUSTMENTS_PER_DAY: int = 2
    ADJUSTMENT_COOLDOWN_MINUTES: int = 30
    PAPER_TRADING_MODE: bool = True
    ENTRY_WINDOW_START: time = time(9, 45)
    ENTRY_WINDOW_END: time = time(14, 30)
    JOURNAL_CONTEXT_COUNT: int = 5
    HEARTBEAT_INTERVAL_MINUTES: int = 30
    GREEKS_SCAN_INTERVAL_SECONDS: int = 300
    NAKED_GREEKS_SCAN_INTERVAL_SECONDS: int = 120

    # Instruments
    NIFTY_ENABLED: bool = True
    SENSEX_ENABLED: bool = True
    NIFTY_LOT_SIZE: int = 65
    SENSEX_LOT_SIZE: int = 20
    NIFTY_STRIKE_GAP: int = 50
    SENSEX_STRIKE_GAP: int = 100
    NIFTY_TICK_SIZE: float = 0.05
    SENSEX_TICK_SIZE: float = 0.05
    NIFTY_INSTRUMENT_TOKEN: int = 256265
    SENSEX_INSTRUMENT_TOKEN: int = 265
    NIFTY_EXPIRY_DAY: str = "Tuesday"
    SENSEX_EXPIRY_DAY: str = "Thursday"

    # VIX
    VIX_INSTRUMENT_TOKEN: int = 264969

    # Risk limits
    NAKED_MAX_POSITION_PCT: float = 0.005
    NAKED_MIN_CONFIDENCE: float = 0.85
    NAKED_MAX_VIX: float = 18.0
    NAKED_MAX_DELTA: float = 0.15
    NAKED_SL_MULTIPLIER: float = 3.0
    MWPL_THRESHOLD_PCT: float = 0.95
    CORRELATION_GUARD_PCT: float = 0.5
    NOTIONAL_LOSS_CAP_PCT: float = 0.02

    # Signal path selection
    BACKTEST_PATH_SWITCH_THRESHOLD_PCT: float = 0.15
    LIVE_PATH_SWITCH_THRESHOLD_PCT: float = 0.08

    # Execution safety
    MARGIN_BUFFER_PCT: float = 0.10
    MULTI_LEG_FILL_TIMEOUT_SECONDS: int = 30
    REPAIR_CLOSE_TIMEOUT_SECONDS: int = 60
    POSITION_ACTION_LOCK_TTL_SECONDS: int = 10
    DTE_CRITICAL_SCAN_INTERVAL_SECONDS: int = 60
    DTE_CRITICAL_HEARTBEAT_MINUTES: int = 10
    DTE_CRITICAL_AUTO_CLOSE_DELTA: float = 0.40
    ITM_THRESHOLD_MULTIPLIER: float = 0.5
    EMERGENCY_LOSS_MULTIPLIER: float = 2.0
    LLM_OUTAGE_EMERGENCY_MINUTES: int = 5

    # Strike selection
    DELTA_TARGET_CALL: float = 0.15
    DELTA_TARGET_PUT: float = 0.15

    # IV crush
    CRUSH_MAX_SIZE_MULTIPLIER: float = 1.25
    CRUSH_HOURS_AWAY_THRESHOLD: int = 8

    # Server
    LOG_LEVEL: str = "INFO"
    ENVIRONMENT: str = "paper"
    LOG_DIR: str = "/var/log/nifty_bot"
    SENTRY_DSN: Optional[str] = None

    # Kite v3 historical data
    KITE_HISTORICAL_LOOKBACK_UNDERLYING_DAYS: int = 730
    KITE_HISTORICAL_LOOKBACK_OPTIONS_DAYS: int = 180
    KITE_HISTORICAL_INTERVAL_SIGNAL: str = "5minute"
    KITE_HISTORICAL_INTERVAL_BACKTEST: str = "day"
    KITE_API_RATE_LIMIT_PER_SEC: int = 3
    KITE_OPTIONS_STRIKES_EITHER_SIDE: int = 10

    # Backtesting
    BACKTEST_DATE_FROM: str = "2023-01-01"
    BACKTEST_DATE_TO: str = "today"
    BACKTEST_SLIPPAGE_POINTS: float = 1.5
    BACKTEST_MIN_LIQUIDITY_OI: int = 100

    # Reporting
    REPORT_OUTPUT_DIR: str = "/var/reports/nifty_bot"
    REPORT_SEND_TELEGRAM: bool = True
    REPORT_EXPORT_CSV: bool = True
    REPORT_EXPORT_PDF: bool = True

    model_config = SettingsConfigDict(env_file='.env', env_file_encoding='utf-8', extra='ignore')

settings = Settings()
