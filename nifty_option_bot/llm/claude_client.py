import asyncio
import json
from loguru import logger
import httpx
from nifty_option_bot.config.settings import settings

class LLMClient:
    """
    Primary: Claude Sonnet 4.5.
    Fallback: GPT-4o.
    Temperature=0. Built-in fallback chain with 5s timeout.
    """
    
    def __init__(self):
        self.claude_key = settings.ANTHROPIC_API_KEY.get_secret_value()
        self.openai_key = settings.OPENAI_API_KEY.get_secret_value()
        self.timeout = settings.LLM_TIMEOUT_SECONDS
        self.claude_model = settings.ANTHROPIC_MODEL
        self.openai_model = settings.OPENAI_MODEL
        self.temp = settings.LLM_CALL_TEMPERATURE

    async def call_claude(self, payload: str) -> dict:
        url = "https://api.anthropic.com/v1/messages"
        headers = {
            "x-api-key": self.claude_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json"
        }
        
        data = {
            "model": self.claude_model,
            "max_tokens": 4096,
            "temperature": self.temp,
            "messages": [
                {"role": "user", "content": payload}
            ]
        }
        
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.post(url, headers=headers, json=data)
            resp.raise_for_status()
            result = resp.json()
            # Assert native JSON output format, extracted from Response text
            # Here we assume Claude returns only valid JSON as prompted
            text_resp = result.get("content", [{}])[0].get("text", "{}")
            return json.loads(text_resp), result.get("model")

    async def call_gpt4o(self, payload: str) -> dict:
        url = "https://api.openai.com/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.openai_key}",
            "Content-Type": "application/json"
        }
        
        data = {
            "model": self.openai_model,
            "response_format": {"type": "json_object"},
            "temperature": self.temp,
            "messages": [
                {"role": "user", "content": payload}
            ]
        }
        
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.post(url, headers=headers, json=data)
            resp.raise_for_status()
            result = resp.json()
            
            text_resp = result.get("choices", [{}])[0].get("message", {}).get("content", "{}")
            return json.loads(text_resp), result.get("model")

    async def get_decision(self, payload: str) -> dict:
        """
        Executes query with fallback logic.
        1. Try Claude. 
        2. If timeout/5xx, retry Claude.
        3. If fail, try GPT-4o.
        4. If fail, return None.
        """
        for attempt in range(2):
            try:
                logger.info(f"Calling Claude {self.claude_model} (Attempt {attempt+1})")
                decision, returned_model = await self.call_claude(payload)
                if returned_model != self.claude_model:
                    logger.warning(f"Model version mismatch! Expected {self.claude_model}, got {returned_model}")
                return decision
            except Exception as e:
                logger.error(f"Claude call failed: {e}")
                
        # Fallback to GPT-4o
        try:
            logger.info(f"Falling back to OpenAi {self.openai_model}")
            decision, returned_model = await self.call_gpt4o(payload)
            if returned_model != self.openai_model:
                logger.warning(f"Model version mismatch! Expected {self.openai_model}, got {returned_model}")
            return decision
        except Exception as e:
            logger.critical(f"GPT-4o fallback failed: {e}. All LLMs reachable.")
            
        return {}
