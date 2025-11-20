from typing import List

from .base import BrokerClient, OrderRequest, OrderResult


class FakeBrokerClient(BrokerClient):
    """
    A fake broker client for testing purposes. It records orders in memory
    and always returns success.
    """

    def __init__(self) -> None:
        self.orders: List[OrderRequest] = []

    def place_market_order(self, order: OrderRequest) -> OrderResult:
        self.orders.append(order)
        # Generate a simple broker order ID based on count
        broker_id = f"fake-{len(self.orders)}"
        return OrderResult(success=True, broker_order_id=broker_id)
