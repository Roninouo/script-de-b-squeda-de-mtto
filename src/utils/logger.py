"""Utilidades de logging centralizado."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

from loguru import logger

LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
LOG_DIR = Path(os.getenv("LOG_DIR", "logs"))
LOG_DIR.mkdir(parents=True, exist_ok=True)

LOG_FILE = LOG_DIR / "busqueda_mantenimiento.log"


def configure_logger(retention: str = "7 days", rotation: str = "10 MB") -> None:
    """Configura loguru para registrar en archivo y consola."""
    logger.remove()
    logger.add(
        LOG_FILE,
        level=LOG_LEVEL,
        format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {name}:{function}:{line} | {message}",
        rotation=rotation,
        retention=retention,
        enqueue=True,
        encoding="utf-8",
        backtrace=True,
        diagnose=False,
    )
    logger.add(
        sink=lambda msg: print(msg, end=""),
        level=LOG_LEVEL,
        colorize=True,
        format="<green>{time:HH:mm:ss}</green> | <level>{level}</level> | <cyan>{message}</cyan>",
    )


def get_logger(name: Optional[str] = None):
    """Obtiene un logger con el nombre especificado."""
    if name:
        return logger.bind(logger_name=name)
    return logger
