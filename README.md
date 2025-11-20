# Forex Trading Webhook Bot

This repository contains a simple FastAPI application that bridges TradingView webhook alerts
to a broker interface. It is designed for educational purposes and demonstrates how to structure
a small service that receives HTTP POST requests, validates payloads, applies basic risk checks,
and submits orders to a broker. In development mode a `FakeBrokerClient` is used, which simply
records orders without interacting with any real broker. For production you can implement your own
broker client (e.g. for Exness via MetaTrader5) by adhering to the `BrokerClient` protocol.

## Project Structure

```
forex-bot/
  app/
    __init__.py
    main.py             # FastAPI entrypoint
    config.py           # Settings and environment handling
    models.py           # Pydantic models for incoming payloads
    broker/
      __init__.py
      base.py           # BrokerClient protocol and data classes
      fake.py           # Fake broker for local testing
    services/
      __init__.py
      trading_service.py  # Orchestrates validation and broker calls
    utils/
      __init__.py
      logging.py        # Application-wide logging configuration
  tests/
    ...
  .env.example
  requirements.txt
  README.md
```

## Running Locally

1. Create and activate a Python virtual environment (optional but recommended).
2. Install the dependencies listed in `requirements.txt`:

   ```bash
   pip install -r requirements.txt
   ```

3. Copy `.env.example` to `.env` and adjust variables as needed.

4. Start the application

  Development (HTTP, automatic reload):

  ```powershell
  uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
  ```

  Production (recommended): run behind a reverse-proxy or cloud platform that terminates TLS

  For cloud deployments (e.g., AWS Elastic Beanstalk, Cloud Run, Heroku, or behind an
  Nginx/Traefik reverse proxy), TLS is typically terminated by the platform. Do not store
  private certificate files in environment variables. Instead, configure TLS at the proxy
  or platform level and expose the app over plain HTTP internally.

  If you need to run the server with local TLS (for testing only), invoke `uvicorn` with
  cert/key file paths directly (avoid putting private keys into `.env`):

  ```powershell
  uvicorn app.main:app --host 0.0.0.0 --port 443 --ssl-certfile /path/fullchain.pem --ssl-keyfile /path/privkey.pem
  ```

5. In another terminal, you can run the unit tests:

   ```bash
   pytest
   ```

By default the service listens on `http://127.0.0.1:8000`. You can access the
interactive API docs at `http://127.0.0.1:8000/docs`.

## Notifications

You can enable Telegram notifications by populating `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_IDS` in your `.env` (comma-separated ids). When the app starts it will send a startup message containing the full URL (including scheme and port) to the configured chat ids.

## Securing the webhook endpoint

If you don't want anonymous POSTs to `/webhook/trade`, configure a shared secret in your environment as `WEBHOOK_SECRET`.

- The server accepts the secret in either:
  - `Authorization: Bearer <secret>` header, or
  - `X-WEBHOOK-SECRET: <secret>` header

- If `WEBHOOK_SECRET` is not set, the endpoint remains open (useful for local testing). In production you should always set `WEBHOOK_SECRET` and configure your CI/CD / platform's environment variables accordingly.

Example (curl):

```bash
curl -X POST "https://your-public-domain/webhook/trade" \
  -H "Authorization: Bearer $WEBHOOK_SECRET" \
  -H "Content-Type: application/json" \
  -d '{"symbol":"EURUSD","side":"buy","volume":0.1}'
```

## Security note

Running a public-facing API on HTTPS should generally be done behind a reverse proxy (e.g. Nginx, Traefik, Cloud Run) that handles TLS termination, request filtering, and rate-limiting. The built-in `uvicorn` TLS options are convenient for testing but not ideal for production deployments.
