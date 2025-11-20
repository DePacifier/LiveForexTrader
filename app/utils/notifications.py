from typing import Optional

from app.config import settings
from app.utils.telegram_messaging_wrapper import TextMessage, send_notifications_to_multiple_chats


async def _notify_text(message: str) -> None:
    """Send a simple text message to all configured chat ids.

    This is a no-op when telegram is not configured (safe for tests).
    """
    bot_token: Optional[str] = settings.telegram_bot_token
    chat_ids = settings.telegram_chat_ids or []
    if not bot_token or not chat_ids:
        return
    strategy = TextMessage(message)
    await send_notifications_to_multiple_chats(strategy, bot_token, chat_ids)


async def notify_server_start() -> None:
    # Build full URL so recipients know how to reach the running server
    scheme = "https" if settings.use_https else "http"
    host = settings.host or "127.0.0.1"
    port = settings.port or 8000
    # Omit the port for default ports (80/443)
    if (scheme == "http" and port == 80) or (scheme == "https" and port == 443):
        url = f"{scheme}://{host}"
    else:
        url = f"{scheme}://{host}:{port}"
    await _notify_text(f"Forex Auto Trader server has started at {url+'/webhook/trade'}")


async def notify_server_stop() -> None:
    await _notify_text("Forex Auto Trader server is shutting down.")


async def notify_trade_received(symbol: str, side: str, volume: float, source: Optional[str] = None) -> None:
    text = f"New trade received: {symbol} {side} {volume} lots"
    if source:
        text += f" (source={source})"
    await _notify_text(text)


async def notify_trade_result(symbol: str, side: str, volume: float, success: bool, broker_order_id: Optional[str] = None, error: Optional[str] = None) -> None:
    if success:
        text = f"Trade executed: {symbol} {side} {volume} lots — broker_id={broker_order_id}"
    else:
        text = f"Trade failed: {symbol} {side} {volume} lots — error={error}"
    await _notify_text(text)
