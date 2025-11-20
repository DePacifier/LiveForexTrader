import os
from pathlib import Path
from typing import List, Optional

from dataclasses import dataclass, field


def load_env_file(path: Path) -> None:
    """
    Populate os.environ with variables from a .env file if present.
    The .env format is KEY=VALUE per line and ignores lines starting with '#'.
    """
    if not path.is_file():
        return
    try:
        with path.open() as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith('#') or '=' not in line:
                    continue
                key, _, value = line.partition('=')
                key = key.strip()
                value = value.strip().strip('"').strip("'")
                # do not override existing environment variables
                if key not in os.environ:
                    os.environ[key] = value
    except OSError:
        # fail silently; environment variables take precedence
        pass


# Attempt to load environment variables from a .env file located
# two levels up from this file (project root).
_project_root = Path(__file__).resolve().parents[2]
load_env_file(_project_root / ".env")


@dataclass
class Settings:
    """
    Simple settings class that reads values from environment variables. We avoid
    external dependencies such as pydantic-settings to maximize portability.
    """
    env: str = field(default_factory=lambda: os.getenv("ENV", "local"))
    mt5_account_id: Optional[int] = field(default=None)
    mt5_password: Optional[str] = field(default=None)
    mt5_server: Optional[str] = field(default=None)
    allowed_symbols: List[str] = field(default_factory=lambda: ["EURUSD", "GBPUSD", "XAUUSD"])
    # Telegram integration
    telegram_bot_token: str | None = field(default=None)
    telegram_chat_ids: List[int] = field(default_factory=list)
    # Optional secret for webhook endpoint. When set, incoming webhook requests
    # must present this value (see README) to be accepted. Leave empty for no auth.
    webhook_secret: Optional[str] = field(default=None)
    # Server / network settings
    host: str = field(default_factory=lambda: os.getenv("HOST", "127.0.0.1"))
    port: int = field(default_factory=lambda: int(os.getenv("PORT", "8000")))
    use_https: bool = field(default_factory=lambda: os.getenv("USE_HTTPS", "false").lower() in ("1", "true", "yes"))
    ssl_certfile: Optional[str] = field(default=None)
    ssl_keyfile: Optional[str] = field(default=None)

    def __post_init__(self) -> None:
        # Populate MT5 credentials from environment if present
        if os.getenv("MT5_ACCOUNT_ID"):
            try:
                self.mt5_account_id = int(os.getenv("MT5_ACCOUNT_ID"))
            except (TypeError, ValueError):
                self.mt5_account_id = None
        if os.getenv("MT5_PASSWORD"):
            self.mt5_password = os.getenv("MT5_PASSWORD")
        if os.getenv("MT5_SERVER"):
            self.mt5_server = os.getenv("MT5_SERVER")
        # Parse allowed symbols from environment
        allowed = os.getenv("ALLOWED_SYMBOLS")
        if allowed:
            symbols = [s.strip() for s in allowed.split(",") if s.strip()]
            self.allowed_symbols = [s.upper() for s in symbols]
        else:
            # Ensure default symbols are uppercase
            self.allowed_symbols = [s.upper() for s in self.allowed_symbols]
        # Parse telegram settings
        bot_tok = os.getenv("TELEGRAM_BOT_TOKEN")
        if bot_tok:
            self.telegram_bot_token = bot_tok
        chat_ids = os.getenv("TELEGRAM_CHAT_IDS")
        if chat_ids:
            ids = [c.strip() for c in chat_ids.split(",") if c.strip()]
            parsed = []
            for v in ids:
                try:
                    parsed.append(int(v))
                except ValueError:
                    # ignore invalid ids
                    continue
            self.telegram_chat_ids = parsed
        # Parse server / network settings
        if os.getenv("HOST"):
            self.host = os.getenv("HOST")
        if os.getenv("PORT"):
            try:
                self.port = int(os.getenv("PORT"))
            except (TypeError, ValueError):
                pass
        if os.getenv("USE_HTTPS"):
            self.use_https = os.getenv("USE_HTTPS").lower() in ("1", "true", "yes")
        if os.getenv("SSL_CERTFILE"):
            self.ssl_certfile = os.getenv("SSL_CERTFILE")
        if os.getenv("SSL_KEYFILE"):
            self.ssl_keyfile = os.getenv("SSL_KEYFILE")
        # Webhook secret
        if os.getenv("WEBHOOK_SECRET"):
            self.webhook_secret = os.getenv("WEBHOOK_SECRET")


# Instantiate a singleton settings object at import time
settings = Settings()
