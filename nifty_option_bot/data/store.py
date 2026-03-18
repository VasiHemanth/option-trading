import asyncio
from typing import List, Optional
from datetime import datetime, date
import uuid
from loguru import logger
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base, Mapped, mapped_column, relationship
from sqlalchemy import String, Numeric, BigInteger, Integer, DateTime, Date, ForeignKey, Index, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB, ARRAY, UUID
from nifty_option_bot.config.settings import settings

Base = declarative_base()

class OHLCVCandle(Base):
    __tablename__ = 'ohlcv_candles'
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    instrument: Mapped[str] = mapped_column(String(16), nullable=False)
    interval: Mapped[str] = mapped_column(String(16), nullable=False)
    ts: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    open: Mapped[float] = mapped_column(Numeric(12, 2))
    high: Mapped[float] = mapped_column(Numeric(12, 2))
    low: Mapped[float] = mapped_column(Numeric(12, 2))
    close: Mapped[float] = mapped_column(Numeric(12, 2))
    volume: Mapped[int] = mapped_column(BigInteger)
    oi: Mapped[int] = mapped_column(BigInteger)
    source: Mapped[str] = mapped_column(String(8), default='kite')

    __table_args__ = (
        UniqueConstraint('instrument', 'interval', 'ts', name='uq_ohlcv_instrument_interval_ts'),
        Index('idx_ohlcv_instrument_ts', 'instrument', 'interval', ts.desc()),
    )

class OptionsChain(Base):
    __tablename__ = 'options_chain'
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    instrument: Mapped[str] = mapped_column(String(16), nullable=False)
    expiry_date: Mapped[date] = mapped_column(Date, nullable=False)
    strike: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    option_type: Mapped[str] = mapped_column(String(2), nullable=False)
    ts: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    open: Mapped[float] = mapped_column(Numeric(10, 2))
    high: Mapped[float] = mapped_column(Numeric(10, 2))
    low: Mapped[float] = mapped_column(Numeric(10, 2))
    close: Mapped[float] = mapped_column(Numeric(10, 2))
    volume: Mapped[int] = mapped_column(BigInteger)
    oi: Mapped[int] = mapped_column(BigInteger)
    oi_change: Mapped[int] = mapped_column(BigInteger)
    iv: Mapped[float] = mapped_column(Numeric(8, 4))
    delta: Mapped[float] = mapped_column(Numeric(8, 4))
    theta: Mapped[float] = mapped_column(Numeric(8, 4))
    vega: Mapped[float] = mapped_column(Numeric(8, 4))
    gamma: Mapped[float] = mapped_column(Numeric(8, 6))
    underlying_close: Mapped[float] = mapped_column(Numeric(12, 2))
    lot_size: Mapped[int] = mapped_column(Integer, nullable=False)
    source: Mapped[str] = mapped_column(String(8), default='kite')

    __table_args__ = (
        UniqueConstraint('instrument', 'expiry_date', 'strike', 'option_type', 'ts', name='uq_options_chain_lookup'),
        Index('idx_options_chain_lookup', 'instrument', 'expiry_date', 'strike', 'option_type', ts.desc()),
    )

class VixHistory(Base):
    __tablename__ = 'vix_history'
    ts: Mapped[datetime] = mapped_column(DateTime(timezone=True), primary_key=True)
    vix_close: Mapped[float] = mapped_column(Numeric(8, 4))
    source: Mapped[str] = mapped_column(String(8), default='kite')

class BacktestRun(Base):
    __tablename__ = 'backtest_runs'
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    run_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), unique=True, nullable=False)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    date_from: Mapped[date] = mapped_column(Date, nullable=False)
    date_to: Mapped[date] = mapped_column(Date, nullable=False)
    strategies: Mapped[List[str]] = mapped_column(ARRAY(Text))
    total_trades: Mapped[Optional[int]] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(16))  # 'running', 'complete', 'failed'

class BacktestTrade(Base):
    __tablename__ = 'backtest_trades'
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    run_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('backtest_runs.run_id'))
    strategy: Mapped[str] = mapped_column(String(64), nullable=False)
    instrument: Mapped[str] = mapped_column(String(16), nullable=False)
    expiry_date: Mapped[date] = mapped_column(Date, nullable=False)
    entry_date: Mapped[date] = mapped_column(Date, nullable=False)
    exit_date: Mapped[Optional[date]] = mapped_column(Date)
    legs: Mapped[dict] = mapped_column(JSONB, nullable=False)
    lot_size: Mapped[int] = mapped_column(Integer, nullable=False)
    lots: Mapped[int] = mapped_column(Integer, nullable=False)
    net_premium_pts: Mapped[Optional[float]] = mapped_column(Numeric(10, 2))
    net_premium_rs: Mapped[Optional[float]] = mapped_column(Numeric(12, 2))
    sl_pts: Mapped[Optional[float]] = mapped_column(Numeric(10, 2))
    target_pts: Mapped[Optional[float]] = mapped_column(Numeric(10, 2))
    exit_premium_pts: Mapped[Optional[float]] = mapped_column(Numeric(10, 2))
    pnl_pts: Mapped[Optional[float]] = mapped_column(Numeric(10, 2))
    pnl_rs: Mapped[Optional[float]] = mapped_column(Numeric(12, 2))
    brokerage_rs: Mapped[Optional[float]] = mapped_column(Numeric(10, 2))
    net_pnl_rs: Mapped[Optional[float]] = mapped_column(Numeric(12, 2))
    exit_reason: Mapped[Optional[str]] = mapped_column(String(32))
    max_adverse_pts: Mapped[Optional[float]] = mapped_column(Numeric(10, 2))
    vix_at_entry: Mapped[Optional[float]] = mapped_column(Numeric(8, 4))
    iv_rank_at_entry: Mapped[Optional[float]] = mapped_column(Numeric(8, 4))
    regime_at_entry: Mapped[Optional[str]] = mapped_column(String(16))

class BacktestPerformance(Base):
    __tablename__ = 'backtest_performance'
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    run_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey('backtest_runs.run_id'))
    strategy: Mapped[str] = mapped_column(String(64), nullable=False)
    instrument: Mapped[str] = mapped_column(String(16), nullable=False)
    total_trades: Mapped[Optional[int]] = mapped_column(Integer)
    winning_trades: Mapped[Optional[int]] = mapped_column(Integer)
    losing_trades: Mapped[Optional[int]] = mapped_column(Integer)
    win_rate_pct: Mapped[Optional[float]] = mapped_column(Numeric(6, 2))
    total_pnl_pts: Mapped[Optional[float]] = mapped_column(Numeric(12, 2))
    total_pnl_rs: Mapped[Optional[float]] = mapped_column(Numeric(14, 2))
    avg_pnl_per_trade_rs: Mapped[Optional[float]] = mapped_column(Numeric(10, 2))
    max_drawdown_rs: Mapped[Optional[float]] = mapped_column(Numeric(12, 2))
    max_drawdown_pct: Mapped[Optional[float]] = mapped_column(Numeric(6, 2))
    sharpe_ratio: Mapped[Optional[float]] = mapped_column(Numeric(8, 4))
    sortino_ratio: Mapped[Optional[float]] = mapped_column(Numeric(8, 4))
    avg_premium_captured_pct: Mapped[Optional[float]] = mapped_column(Numeric(6, 2))
    expiry_worthless_pct: Mapped[Optional[float]] = mapped_column(Numeric(6, 2))

    __table_args__ = (
        UniqueConstraint('run_id', 'strategy', 'instrument', name='uq_performance_lookup'),
    )

class DatabaseStore:
    def __init__(self, db_url: str = settings.POSTGRES_URL):
        self.engine = create_async_engine(db_url, echo=False)
        self.async_session = async_sessionmaker(self.engine, expire_on_commit=False, class_=AsyncSession)

    async def init_db(self):
        """Initialize database by creating all tables if they don't exist."""
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        logger.info("Database tables initialized successfully.")

    def get_session(self) -> AsyncSession:
        return self.async_session()
