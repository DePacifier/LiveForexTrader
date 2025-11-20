import logging


def get_logger() -> logging.Logger:
    """
    Configure and return a logger for the application. The logger writes
    to standard output with a human-friendly format.
    """
    logger = logging.getLogger("forex_bot")
    # Avoid adding multiple handlers if this function is called multiple times
    if not logger.handlers:
        logger.setLevel(logging.INFO)
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            "%(asctime)s [%(levelname)s] %(name)s - %(message)s"
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    return logger


logger = get_logger()
