from __future__ import annotations

import logging
from pathlib import Path

# Simple logging setup function to configure file and console logging
def setup_logging(log_file_path: Path, level: int = logging.INFO) -> None:
    log_file_path.parent.mkdir(parents=True, exist_ok=True)

    # Define a consistent log format with timestamps, log level, logger name, and message
    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    root_logger = logging.getLogger()
    root_logger.setLevel(level)

    if root_logger.handlers:
        root_logger.handlers.clear()

    file_handler = logging.FileHandler(log_file_path, encoding="utf-8")
    file_handler.setLevel(level)
    file_handler.setFormatter(formatter)

    console_handler = logging.StreamHandler()
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)

    root_logger.addHandler(file_handler)
    root_logger.addHandler(console_handler)
