"""Scheduler diario que ejecuta la búsqueda y envío a la hora configurada."""
from __future__ import annotations

import time

import schedule
import pytz

from ..utils.logger import get_logger
from ..utils.config import Config
from .service import JobSearchService

logger = get_logger(__name__)


def configurar_scheduler(config: Config, service: JobSearchService) -> None:
    """Configura y ejecuta el scheduler para búsquedas diarias."""
    timezone = pytz.timezone(config.scheduler.timezone)
    horario = f"{config.scheduler.hora:02d}:{config.scheduler.minuto:02d}"

    def job() -> None:
        """Ejecuta la búsqueda y envío de resultados."""
        logger.info("Ejecución programada iniciada")
        ofertas = service.ejecutar_busqueda()
        service.enviar_resultados(ofertas)
        logger.info("Ejecución programada completada")

    # Registrar la tarea UNA SOLA VEZ, fuera del job
    schedule.every().day.at(horario, tz=timezone).do(job)
    logger.info(f"Scheduler configurado para las {horario} ({config.scheduler.timezone})")

    while True:
        schedule.run_pending()
        time.sleep(30)
