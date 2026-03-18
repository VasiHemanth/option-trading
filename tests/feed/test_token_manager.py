import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from nifty_option_bot.feed.token_manager import TokenManager
from datetime import datetime
from zoneinfo import ZoneInfo

@pytest.fixture
def mock_redis():
    mock = AsyncMock()
    # By default, mock get won't return anything
    mock.get.return_value = None
    return mock

@pytest.fixture
def token_manager(mock_redis):
    # Patch the settings so we don't need real ones
    with patch("nifty_option_bot.feed.token_manager.settings") as mock_settings:
        mock_settings.ZERODHA_API_KEY = "test_key"
        mock_settings.ZERODHA_API_SECRET.get_secret_value.return_value = "test_secret"
        
        tm = TokenManager(mock_redis)
        yield tm

@pytest.mark.asyncio
async def test_get_access_token_exists(token_manager, mock_redis):
    mock_redis.get.return_value = b"some_token"
    token = await token_manager.get_access_token()
    assert token == "some_token"
    mock_redis.get.assert_called_with("zerodha:access_token")

@pytest.mark.asyncio
async def test_get_access_token_none(token_manager, mock_redis):
    mock_redis.get.return_value = None
    token = await token_manager.get_access_token()
    assert token is None

@pytest.mark.asyncio
async def test_generate_session_success(token_manager, mock_redis):
    with patch.object(token_manager.kite, "generate_session") as mock_gen:
        mock_gen.return_value = {"access_token": "new_access_token"}
        
        result = await token_manager.generate_session("request_123")
        assert result is True
        
        mock_redis.set.assert_any_call("zerodha:access_token", "new_access_token")
        
        # Check that expiry was set
        set_calls = mock_redis.set.call_args_list
        # Second call should be setting the expiry
        args, _ = set_calls[1]
        assert args[0] == "zerodha:token_expiry"

@pytest.mark.asyncio
async def test_generate_session_failure(token_manager, mock_redis):
    with patch.object(token_manager.kite, "generate_session") as mock_gen:
        mock_gen.side_effect = Exception("API Error")
        
        result = await token_manager.generate_session("request_123")
        assert result is False
        mock_redis.set.assert_not_called()

@pytest.mark.asyncio
async def test_manual_fallback(token_manager, mock_redis):
    result = await token_manager.manual_fallback("manual_token_abc")
    assert result is True
    
    set_calls = mock_redis.set.call_args_list
    assert set_calls[0][0][0] == "zerodha:access_token"
    assert set_calls[0][0][1] == "manual_token_abc"
    
    assert set_calls[1][0][0] == "zerodha:token_expiry"
