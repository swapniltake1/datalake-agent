import logging
import os
from logging.handlers import RotatingFileHandler

_CONFIGURED = False

def setup_logging(log_to_file: bool = True, log_dir: str = "logs"):
    global _CONFIGURED
    if _CONFIGURED:
        return

    log_format = "%(asctime)s | %(levelname)-7s | %(name)s | %(message)s"
    date_format = "%H:%M:%S"

    handlers = [logging.StreamHandler()]

    if log_to_file:
        os.makedirs(log_dir, exist_ok=True)
        file_handler = RotatingFileHandler(
            os.path.join(log_dir, "app.log"),
            maxBytes=5 * 1024 * 1024,  # 5 MB per file
            backupCount=3,
            encoding="utf-8",
        )
        handlers.append(file_handler)

    logging.basicConfig(
        level=logging.INFO,
        format=log_format,
        datefmt=date_format,
        handlers=handlers,
    )

    # Silence noisy third-party HTTP/SDK logs across the entire project
    for noisy_lib in ["httpx", "httpcore", "google_genai", "openai", "urllib3"]:
        logging.getLogger(noisy_lib).setLevel(logging.WARNING)

    _CONFIGURED = True

def get_logger(name: str) -> logging.Logger:
    setup_logging()
    return logging.getLogger(name)
