from typing import Optional

from app.config import settings
from app.models import TradeWebhook
from app.broker.base import BrokerClient, OrderRequest, OrderResult


class TradingService:
    """
    Service layer that validates incoming webhook payloads, applies
    simple risk rules, and delegates order placement to a broker client.
    """

    def __init__(self, broker_client: BrokerClient):
        self.broker_client = broker_client

    def execute_from_webhook(self, payload: TradeWebhook) -> OrderResult:
        # Ensure the symbol is allowed
        if payload.symbol not in settings.allowed_symbols:
            return OrderResult(success=False, error=f"Symbol {payload.symbol} not allowed")

        # Simple volume limit (prevent excessive positions)
        max_volume = 50
        if payload.volume > max_volume:
            return OrderResult(success=False, error="Volume too large")

        order = OrderRequest(
            symbol=payload.symbol,
            side=payload.side,
            volume=payload.volume,
            tp=payload.tp,
            sl=payload.sl,
        )
        return self.broker_client.place_market_order(order)
