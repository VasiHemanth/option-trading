from loguru import logger
from typing import Dict, Any

class EmailEngine:
    """
    Sends weekly summary reports every Friday after market close (15:45 IST)
    containing HTML tables of trades, selectivity, capital growth, and compounded margin.
    """
    def __init__(self):
        # SMTP details would generally be injected here
        pass

    async def send_weekly_report(self, report_data: Dict[str, Any]):
        """
        Builds HTML and sends email summary of the week.
        """
        logger.info("Generating Weekly Summary Email Report...")
        
        # In a real implementation:
        # 1. Structure HTML template
        # 2. Fill with metrics: R:R accuracy, selectivity score, capital, pnl
        # 3. Use aiosmtplib to send
        
        html_content = f"""
        <h2>Weekly Bot Performance Summary</h2>
        <p><b>Status:</b> {report_data.get('status', 'hunting')}</p>
        <p><b>Realised P&L:</b> ₹{report_data.get('pnl_realised', 0.0):.2f}</p>
        <p><b>New Capital Base:</b> ₹{report_data.get('target_amount', 0.0):.2f}</p>
        """

        # Mocking physical send
        logger.info(f"Weekly email prepared, tracking {len(report_data)} metrics elements.")
        # await aiosmtplib.send(...) 
