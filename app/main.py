from fastapi import FastAPI, HTTPException, status, Request
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager

from app.config import settings
from app.models import TradeWebhook
from app.services import TradingService
from app.utils.logging import logger
from app.utils import notifications


@asynccontextmanager
async def lifespan(app):
    logger.info("Application startup event")
    try:
        try:
            await notifications.notify_server_start()
        except Exception:
            logger.exception("Failed to send startup notification")
        yield
    finally:
        logger.info("Application shutdown event")
        try:
            await notifications.notify_server_stop()
        except Exception:
            logger.exception("Failed to send shutdown notification")


# Initialize the FastAPI application with lifespan handlers
app = FastAPI(title="Forex Auto Trader", lifespan=lifespan)

# Select broker client based on environment
if settings.env.lower() == "local":
    from app.broker.fake import FakeBrokerClient
    
    broker_client = FakeBrokerClient()
    logger.info("Using FakeBrokerClient (ENV=%s)", settings.env)
else:
    from app.broker.mt5_client import ExnessMt5BrokerClient
    # In production you would initialize a real broker client
    broker_client = ExnessMt5BrokerClient()
    logger.info("Using ExnessMt5BrokerClient (ENV=%s)", settings.env)

# Create a single TradingService instance reused across requests
trading_service = TradingService(broker_client)


@app.post("/webhook/trade")
async def handle_trade_webhook(request: Request, payload: TradeWebhook):
    """
    Endpoint to receive TradingView webhook payloads. Validates the request,
    applies risk checks, and delegates to the broker.
    """
    # Authenticate incoming webhook if a secret is configured
    if settings.webhook_secret:
        auth_header = request.headers.get("authorization")
        header_secret = request.headers.get("x-webhook-secret")
        valid = False
        if auth_header and auth_header.lower().startswith("bearer "):
            token = auth_header.split(None, 1)[1]
            if token == settings.webhook_secret:
                valid = True
        if header_secret and header_secret == settings.webhook_secret:
            valid = True
        if not valid:
            logger.warning("Unauthorized webhook request")
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail={"error": "unauthorized"})

    # Use model_dump to avoid deprecation warning in Pydantic v2
    logger.info("Received webhook: %s", payload.model_dump())
    # Notify that a trade webhook was received (non-blocking when not configured)
    try:
        await notifications.notify_trade_received(payload.symbol, payload.side, payload.volume, payload.source)
    except Exception:
        # Failures in notification should not break the main flow
        logger.exception("Failed to send trade received notification")

    result = trading_service.execute_from_webhook(payload)
    if not result.success:
        logger.warning("Order rejected: %s", result.error)
        # Return 400 so caller knows the payload was invalid or refused
        try:
            await notifications.notify_trade_result(payload.symbol, payload.side, payload.volume, False, error=result.error)
        except Exception:
            logger.exception("Failed to send trade failed notification")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error": result.error}
        )
    logger.info("Order placed successfully with broker id: %s", result.broker_order_id)
    try:
        await notifications.notify_trade_result(payload.symbol, payload.side, payload.volume, True, broker_order_id=result.broker_order_id)
    except Exception:
        logger.exception("Failed to send trade success notification")
    return JSONResponse(content={"status": "ok", "broker_order_id": result.broker_order_id})


if __name__ == "__main__":
    # Convenience runner for local development. Cloud deployments typically
    # terminate TLS at the load balancer / reverse proxy so you don't need to
    # supply certificate files in environment variables.
    try:
        import uvicorn
    except Exception:
        raise RuntimeError("uvicorn is required to run the app directly")

    host = settings.host or "127.0.0.1"
    port = settings.port or 8000

    # If USE_HTTPS is set and cert paths are provided, run with TLS. If USE_HTTPS
    # is set but certs are missing, log a warning and run without TLS (safer for
    # cloud deployments where TLS should be handled externally).
    ssl_certfile = getattr(settings, "ssl_certfile", None)
    ssl_keyfile = getattr(settings, "ssl_keyfile", None)

    if settings.use_https and ssl_certfile and ssl_keyfile:
        uvicorn.run("app.main:app", host=host, port=port, ssl_certfile=ssl_certfile, ssl_keyfile=ssl_keyfile)
    else:
        if settings.use_https and not (ssl_certfile and ssl_keyfile):
            logger.warning("USE_HTTPS=true but SSL cert/key not configured; running without TLS. In cloud deployments, terminate TLS at the platform level.")
        uvicorn.run("app.main:app", host=host, port=port)










