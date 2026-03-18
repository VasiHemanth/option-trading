from typing import List, Dict
import pandas as pd
import numpy as np
from loguru import logger

class PerformanceMetrics:
    """
    Computes quantitative financial and LLM diagnostic metrics 
    for backtest and live portfolio returns.
    """
    def __init__(self, risk_free_rate_pct: float = 7.0):
        self.rf = risk_free_rate_pct / 100.0 / 252.0  # Daily risk-free rate approximation

    def calculate_tearsheet_metrics(self, df_trades: pd.DataFrame, initial_capital: float) -> Dict:
        """
        Expects a DataFrame of closed trades with 'realised_pnl' and 'exit_time'.
        """
        if df_trades.empty:
            return {}

        wins = df_trades[df_trades['realised_pnl'] > 0]
        losses = df_trades[df_trades['realised_pnl'] <= 0]
        
        win_rate = len(wins) / len(df_trades) if len(df_trades) > 0 else 0
        avg_win = wins['realised_pnl'].mean() if not wins.empty else 0
        avg_loss = losses['realised_pnl'].mean() if not losses.empty else 0
        profit_factor = abs(wins['realised_pnl'].sum() / losses['realised_pnl'].sum()) if losses['realised_pnl'].sum() != 0 else float('inf')

        # Generate equity curve for Drawdown and Sharpe
        df_trades = df_trades.sort_values(by='exit_time')
        df_trades['cumulative_pnl'] = df_trades['realised_pnl'].cumsum()
        df_trades['equity'] = initial_capital + df_trades['cumulative_pnl']
        df_trades['high_watermark'] = df_trades['equity'].cummax()
        df_trades['drawdown'] = (df_trades['equity'] - df_trades['high_watermark']) / df_trades['high_watermark']
        
        max_drawdown = df_trades['drawdown'].min()
        
        # Simulated daily returns for Sharpe/Calmar (needs daily grouping in reality)
        # Using simplified Trade-level mean return for demonstration
        mean_return = (df_trades['realised_pnl'] / initial_capital).mean()
        std_dev = (df_trades['realised_pnl'] / initial_capital).std()
        
        sharpe_ratio = (mean_return - self.rf) / std_dev * np.sqrt(252) if std_dev > 0 else 0
        calmar_ratio = abs((df_trades['cumulative_pnl'].iloc[-1] / initial_capital) / max_drawdown) if max_drawdown < 0 else 0
        
        return {
            "total_trades": len(df_trades),
            "win_rate": win_rate,
            "avg_win": avg_win,
            "avg_loss": avg_loss,
            "profit_factor": profit_factor,
            "max_drawdown": max_drawdown,
            "sharpe_ratio": sharpe_ratio,
            "calmar_ratio": calmar_ratio
        }
