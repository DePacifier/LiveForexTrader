from pydantic import BaseModel, Field, field_validator


class TradeWebhook(BaseModel):
    """
    Pydantic model representing the expected payload from TradingView.
    """
    symbol: str = Field(..., description="Trading pair symbol, e.g. EURUSD")
    side: str = Field(..., description="Order side: 'buy' or 'sell'")
    volume: float = Field(..., gt=0, description="Trade volume in lots, must be positive")
    order_type: str = Field(default="market", description="Order type, default is 'market'")
    tp: float | None = Field(default=None, description="Take profit price (optional)")
    sl: float | None = Field(default=None, description="Stop loss price (optional)")
    source: str | None = Field(default=None, description="Source of the alert, optional")
    strategy: str | None = Field(default=None, description="Strategy identifier, optional")
    nonce: str | None = Field(default=None, description="Unique identifier for the alert, optional")
    # Optional authentication token inside payload for webhook callers
    auth: str | None = Field(default=None, description="Optional webhook auth token")

    @field_validator("side")
    def validate_side(cls, v: str) -> str:
        v_lower = v.lower()
        if v_lower not in {"buy", "sell"}:
            raise ValueError("side must be 'buy' or 'sell'")
        return v_lower

    @field_validator("symbol")
    def uppercase_symbol(cls, v: str) -> str:
        return v.upper()

    @field_validator("order_type")
    def validate_order_type(cls, v: str) -> str:
        # For now we only support market orders; keep placeholder for future use
        if v.lower() != "market":
            raise ValueError("order_type must be 'market'")
        return v.lower()
