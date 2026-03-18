import os
from loguru import logger
from typing import Dict, Any

class ReportExporter:
    """
    Renders pure HTML / PDF tearsheets containing embedded visual charts 
    generated from the ReportBuilder datasets.
    """
    def __init__(self, output_dir: str = "reports/"):
        self.output_dir = output_dir
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)

    def export_html(self, data: Dict[str, Any]) -> str:
        """
        Generates an HTML file representing the backtest or live trading performance.
        (Visualizations typically done here using e.g. matplotlib/plotly encoded to base64)
        """
        run_id = data.get("run_id", "live")
        metrics = data.get("metrics", {})
        
        html_content = f"""
        <html>
        <head>
            <title>Performance Report: {run_id}</title>
            <style>
                body {{ font-family: sans-serif; padding: 20px; }}
                table, th, td {{ border: 1px solid black; border-collapse: collapse; padding: 10px; }}
            </style>
        </head>
        <body>
            <h1>Automated Option Bot Performance</h1>
            <h2>Run ID: {run_id}</h2>
            
            <h3>Key Metrics</h3>
            <table>
                <tr><th>Metric</th><th>Value</th></tr>
                <tr><td>Win Rate</td><td>{metrics.get('win_rate', 0):.2%}</td></tr>
                <tr><td>Profit Factor</td><td>{metrics.get('profit_factor', 0):.2f}</td></tr>
                <tr><td>Max Drawdown</td><td>{metrics.get('max_drawdown', 0):.2%}</td></tr>
                <tr><td>Sharpe Ratio</td><td>{metrics.get('sharpe_ratio', 0):.2f}</td></tr>
            </table>
            
            <h3>Monthly Returns (mock)</h3>
            <p>{data.get('monthly_returns', {})}</p>
        </body>
        </html>
        """
        
        file_path = os.path.join(self.output_dir, f"report_{run_id}.html")
        with open(file_path, "w") as f:
            f.write(html_content)
            
        logger.info(f"Report exported successfully to {file_path}")
        return file_path
