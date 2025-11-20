from dataclasses import dataclass
from typing import Protocol, Optional


@dataclass
class OrderRequest:
    """
    Internal representation of an order request.
    """
    symbol: str
    side: str
    volume: float
    tp: Optional[float] = None
    sl: Optional[float] = None


@dataclass
class OrderResult:
    """
    Result of placing an order through a broker.
    """
    success: bool
    broker_order_id: Optional[str] = None
    error: Optional[str] = None


class BrokerClient(Protocol):
    """
    Protocol that any broker client implementation must follow.
    """

    def place_market_order(self, order: OrderRequest) -> OrderResult:
        """
        Place a market order via the broker.

        Args:
            order: the order details

        Returns:
            An OrderResult indicating success or failure.
        """
        ...
