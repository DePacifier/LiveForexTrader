from __future__ import annotations

from typing import Optional

import MetaTrader5 as mt5  # You must install this: pip install MetaTrader5

from app.config import settings
from app.broker.base import BrokerClient, OrderRequest, OrderResult
from app.utils.logging import logger


class ExnessMt5BrokerClient(BrokerClient):
    """
    BrokerClient implementation that sends market orders to an Exness MT5 account
    using the official MetaTrader5 Python package.

    Design choices:
    - Initialize and login once in __init__, keep the connection open.
    - Use TRADE_ACTION_DEAL for market execution.
    - Attach SL/TP at order-open time, as absolute price levels.
    - Use ORDER_TIME_GTC and ORDER_FILLING_IOC (common for FX; adjust if your
      broker requires a different filling mode).
    """

    def __init__(self) -> None:
        # Basic credential sanity checks before touching MT5
        if settings.mt5_account_id is None:
            raise RuntimeError("MT5_ACCOUNT_ID is not configured")
        if not settings.mt5_password:
            raise RuntimeError("MT5_PASSWORD is not configured")
        if not settings.mt5_server:
            raise RuntimeError("MT5_SERVER is not configured")

        logger.info(
            "Initializing MetaTrader5 for account %s on server %s",
            settings.mt5_account_id,
            settings.mt5_server,
        )

        # 1) Initialize MT5 terminal
        if not mt5.initialize():
            err = mt5.last_error()
            logger.error("MetaTrader5 initialize() failed: %s", err)
            raise RuntimeError(f"MetaTrader5 initialize() failed: {err}")

        # 2) Login to the trading account
        login_ok = mt5.login(
            settings.mt5_account_id,
            password=settings.mt5_password,
            server=settings.mt5_server,
        )
        if not login_ok:
            err = mt5.last_error()
            logger.error("MetaTrader5 login() failed: %s", err)
            # Close connection to avoid leaving a half-open session
            mt5.shutdown()
            raise RuntimeError(f"MetaTrader5 login() failed: {err}")

        logger.info(
            "Successfully connected to MT5 account %s on server %s",
            settings.mt5_account_id,
            settings.mt5_server,
        )

    def place_market_order(self, order: OrderRequest) -> OrderResult:
        """
        Place a market order with optional SL/TP.

        - order.symbol: e.g. "EURUSD"
        - order.side: "buy" | "sell"
        - order.volume: lots (float > 0)
        - order.sl: optional stop-loss price (absolute)
        - order.tp: optional take-profit price (absolute)
        """
        symbol = order.symbol.upper()
        side = order.side.lower()

        # 1) Ensure symbol is available in MarketWatch
        symbol_info = mt5.symbol_info(symbol)
        if symbol_info is None:
            logger.error("Symbol %s not found in MT5", symbol)
            return OrderResult(
                success=False,
                error=f"Symbol {symbol} not found in MetaTrader5",
            )

        if not symbol_info.visible:
            if not mt5.symbol_select(symbol, True):
                logger.error("Failed to select symbol %s in MT5", symbol)
                return OrderResult(
                    success=False,
                    error=f"Failed to select symbol {symbol} in MetaTrader5",
                )

        # 2) Get current market prices
        tick = mt5.symbol_info_tick(symbol)
        if tick is None:
            logger.error("No tick data for symbol %s", symbol)
            return OrderResult(
                success=False,
                error=f"No market data available for symbol {symbol}",
            )

        if side == "buy":
            mt5_order_type = mt5.ORDER_TYPE_BUY
            price = tick.ask
        elif side == "sell":
            mt5_order_type = mt5.ORDER_TYPE_SELL
            price = tick.bid
        else:
            logger.error("Unsupported order side: %s", order.side)
            return OrderResult(
                success=False,
                error=f"Unsupported side '{order.side}', expected 'buy' or 'sell'",
            )

        # 3) Normalize SL/TP: MT5 expects float (0.0 means "no SL/TP")
        sl_price: float = float(order.sl) if order.sl is not None else 0.0
        tp_price: float = float(order.tp) if order.tp is not None else 0.0

        # 4) Build the request according to MqlTradeRequest structure
        #    See: https://www.mql5.com/en/docs/python_metatrader5/mt5ordersend_py
        #    - TRADE_ACTION_DEAL executes immediately at market price.
        #    - type_time = ORDER_TIME_GTC ("good till cancelled").
        #    - type_filling = ORDER_FILLING_IOC ("immediate or cancel").
        #      If your broker requires ORDER_FILLING_RETURN or FOK, adjust here.
        request = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": symbol,
            "volume": float(order.volume),
            "type": mt5_order_type,
            "price": price,
            "sl": sl_price,
            "tp": tp_price,
            "deviation": 10,  # max slippage in points; tune for your needs
            "magic": 123456,  # arbitrary EA ID so you can identify these trades
            "comment": "TradingView webhook order",
            "type_time": mt5.ORDER_TIME_GTC,
            "type_filling": mt5.ORDER_FILLING_IOC,
        }

        logger.info("Sending MT5 order request: %s", request)

        # 5) Send order
        result = mt5.order_send(request)

        if result is None:
            err = mt5.last_error()
            logger.error("MetaTrader5 order_send() returned None: %s", err)
            return OrderResult(
                success=False,
                error=f"order_send() failed: {err}",
            )

        # Debug logging of full result can be very helpful when tuning:
        logger.info(
            "MT5 order_send() result: retcode=%s, comment=%s",
            getattr(result, "retcode", None),
            getattr(result, "comment", None),
        )

        # 6) Check retcode for success
        if result.retcode != mt5.TRADE_RETCODE_DONE:
            # Common issues: bad filling mode, not enough money, invalid stops, etc.
            logger.error(
                "MT5 order failed, retcode=%s, comment=%s",
                result.retcode,
                result.comment,
            )
            return OrderResult(
                success=False,
                error=f"MT5 order failed, retcode={result.retcode}, comment={result.comment}",
            )

        # On success, result.order is usually the ticket; fall back to result.deal if needed.
        broker_id: Optional[int] = getattr(result, "order", None) or getattr(
            result, "deal", None
        )

        logger.info("Order placed successfully, MT5 ticket=%s", broker_id)

        return OrderResult(
            success=True,
            broker_order_id=str(broker_id) if broker_id is not None else None,
            error=None,
        )