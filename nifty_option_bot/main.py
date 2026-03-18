import asyncio
import signal
import sys
from loguru import logger
import redis.asyncio as redis
from kiteconnect import KiteConnect

from nifty_option_bot.config.settings import settings
from nifty_option_bot.data.store import DatabaseStore
from nifty_option_bot.feed.token_manager import TokenManager
from nifty_option_bot.feed.watchdog import FeedWatchdog
from nifty_option_bot.feed.candle_aggregator import CandleAggregator
from nifty_option_bot.feed.oi_accumulator import OIAccumulator
from nifty_option_bot.signals import regime, path1_indicators, path2_price_action, conflict_checker
from nifty_option_bot.backtest.selector import PathSelector
from nifty_option_bot.gates import time_gate, expiry_gate, calendar_gate
from nifty_option_bot.options.chain_parser import ChainParser
from nifty_option_bot.options.greeks_engine import GreeksEngine
from nifty_option_bot.options.vix_strike_engine import VixStrikeEngine
from nifty_option_bot.options.instrument_router import InstrumentRouter
from nifty_option_bot.capital.weekly_tracker import WeeklyTracker
from nifty_option_bot.capital.compounding import CompoundingEngine
from nifty_option_bot.llm.prompt_builder import PromptBuilder
from nifty_option_bot.llm.claude_client import LLMClient
from nifty_option_bot.llm.output_validator import OutputValidator
from nifty_option_bot.risk.position_sizer import PositionSizer
from nifty_option_bot.risk.exposure_guard import ExposureGuard
from nifty_option_bot.risk.circuit_breaker import CircuitBreaker
from nifty_option_bot.risk.broker_sl_manager import BrokerSLManager
from nifty_option_bot.reconciliation.broker_reconciler import BrokerReconciler
from nifty_option_bot.execution.adjustment_engine import AdjustmentEngine
from nifty_option_bot.execution.heartbeat_monitor import HeartbeatMonitor
from nifty_option_bot.execution.order_executor import OrderExecutor
from nifty_option_bot.execution.fill_monitor import FillMonitor
from nifty_option_bot.journal.trade_journal import TradeJournal
from nifty_option_bot.journal.evaluator import TradeEvaluator
from nifty_option_bot.journal.pattern_analyser import PatternAnalyser
from nifty_option_bot.shadow.paper_mode import ShadowPaperMode
from nifty_option_bot.alerts.telegram_engine import TelegramEngine
from nifty_option_bot.alerts.email_engine import EmailEngine

class NiftyOptionBot:
    def __init__(self):
        self.is_running = True
        logger.add("logs/bot.log", rotation="10 MB")

    async def on_candle_complete(self, candle: dict):
        logger.info(f"New 5m candle completed: {candle}")
        # Signal Generation pipeline would trigger here, passing df to paths
        pass

    async def emergency_halt(self):
        logger.critical("EMERGENCY HALT INITIATED")
        self.is_running = False

    def handle_signal(self, sig, frame):
        logger.info("Shutdown signal received, initiating graceful shutdown...")
        self.is_running = False

    async def run(self):
        signal.signal(signal.SIGINT, self.handle_signal)
        signal.signal(signal.SIGTERM, self.handle_signal)

        logger.info("Initializing dependencies...")
        redis_client = redis.Redis.from_url(settings.REDIS_URL, decode_responses=False)
        db_store = DatabaseStore(settings.DATABASE_URL.get_secret_value())
        await db_store.init_db()

        # Initialize Kite
        kite = KiteConnect(api_key=settings.ZERODHA_API_KEY.get_secret_value())
        token_manager = TokenManager(redis_client)
        # Assuming token is already set up for today
        access_token = await token_manager.get_valid_token()
        if access_token:
            kite.set_access_token(access_token)

        # Alerts
        telegram = TelegramEngine(redis_client)
        
        # Reconciliation
        reconciler = BrokerReconciler(kite, redis_client, db_store)
        is_reconciled = await reconciler.run_reconciliation()
        if not is_reconciled:
            logger.critical("Bot halted pending reconciliation /confirm from Telegram.")
            # In live, loop until /confirm -> redis status update
            return

        # Components
        breaker = CircuitBreaker(self.emergency_halt)
        oi_acc = OIAccumulator()
        watchdog = FeedWatchdog(on_feed_failure=self.emergency_halt)
        aggregator = CandleAggregator(self.on_candle_complete)
        router = InstrumentRouter()
        llm_client = LLMClient()
        fill_monitor = FillMonitor(kite)
        executor = OrderExecutor(kite, fill_monitor)
        adjuster = AdjustmentEngine(llm_client, executor)

        logger.info("Bot successfully initialized. Polling main loop...")
        
        while self.is_running:
            try:
                # Main orchestration event loop (every 1 second tick processing)
                # 1. circuit breaker evaluation
                breaker.evaluate_tick_mtm([], {}) # mock inputs
                
                # 2. Tick passing to OI and Aggregator is simulated here
                # In production, this runs within the KiteTicker WebSocket on_ticks callback
                await asyncio.sleep(1)
                
            except Exception as e:
                logger.error(f"Error in main orchestration loop: {e}")
                await asyncio.sleep(1)

        logger.info("Graceful shutdown complete. Exiting.")
        
if __name__ == "__main__":
    bot = NiftyOptionBot()
    asyncio.run(bot.run())
