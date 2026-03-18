import pandas as pd
from typing import Dict, List
from loguru import logger
from nifty_option_bot.reporting.metrics import PerformanceMetrics

class ReportBuilder:
    """
    Retrieves data from PostgreSQL and applies the Metrics engine 
    to build aggregated datasets for the Exporter.
    """
    def __init__(self, db_store):
        self.db = db_store
        self.metrics_engine = PerformanceMetrics()

    async def fetch_run_trades(self, run_id: str) -> pd.DataFrame:
        """Fetch simulated (or live) trades from the database for a specific run."""
        # Simulated DB fetch
        # async with self.db.get_session() as session:
        #    ...
        logger.info(f"Fetching trades for run {run_id}")
        return pd.DataFrame() 

    async def build_tear_sheet_data(self, run_id: str, initial_capital: float = 1000000.0) -> Dict:
        """
        Structure final dashboard data object.
        """
        df = await self.fetch_run_trades(run_id)
        
        # If no data, return empty mock
        if df.empty:
            logger.warning("No data found for tear sheet generation.")
            return {"metrics": {}, "monthly_returns": {}}
            
        metrics = self.metrics_engine.calculate_tearsheet_metrics(df, initial_capital)
        
        # Build Monthly group returns
        df['month'] = pd.to_datetime(df['exit_time']).dt.to_period('M')
        monthly_grouped = df.groupby('month')['realised_pnl'].sum().reset_index()
        monthly_returns = dict(zip(monthly_grouped['month'].astype(str), monthly_grouped['realised_pnl']))
        
        return {
            "run_id": run_id,
            "metrics": metrics,
            "monthly_returns": monthly_returns,
            # Pass original df for plotting chart if needed
            "equity_curve": df[['exit_time', 'equity']].to_dict('records') if 'equity' in df.columns else []
        }
