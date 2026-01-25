"""Servicio principal que integra agregación, persistencia y notificación."""
from __future__ import annotations

from datetime import datetime
from typing import Iterable, List

import pytz

from ..utils.config import Config
from ..utils.emailer import enviar_correo
from ..utils.logger import get_logger
from .aggregator import Aggregator
from .models import JobOffer
from .persistence import PersistenceManager

logger = get_logger(__name__)


class JobSearchService:
    def __init__(self, config: Config) -> None:
        self.config = config
        self.aggregator = Aggregator(config)
        self.persistence = PersistenceManager(
            usar_sqlite=config.persistencia.usar_sqlite,
            ruta_sqlite=config.persistencia.ruta_sqlite,
            exportar_csv=config.persistencia.exportar_csv,
            ruta_csv=config.persistencia.ruta_csv,
        )

    def ejecutar_busqueda(self) -> List[JobOffer]:
        ofertas = self.aggregator.recolectar()
        self.persistence.guardar(ofertas)
        return ofertas

    def obtener_solo_novedades(self, ofertas: Iterable[JobOffer]) -> List[JobOffer]:
        """Filtra las ofertas para retornar solo las que no existían previamente."""
        return self.persistence.filtrar_nuevas(ofertas)

    def enviar_resultados(
        self, 
        ofertas: Iterable[JobOffer], 
        solo_novedades: bool = True
    ) -> None:
        if not self.config.notificaciones.enviar_correo:
            logger.info("El envío de correo está deshabilitado en la configuración")
            return
        destinatario = self._obtener_destinatario()
        if not destinatario:
            logger.warning("No se configuró GMAIL_RECIPIENT. Se omite el envío de correo")
            return

        # Filtrar solo novedades si está habilitado
        ofertas_lista = list(ofertas)
        if solo_novedades:
            ofertas_lista = self.obtener_solo_novedades(ofertas_lista)
            logger.info(f"Enviando solo {len(ofertas_lista)} ofertas nuevas por correo")

        tz = pytz.timezone(self.config.scheduler.timezone)
        fecha_actual = datetime.now(tz).strftime("%Y-%m-%d")
        enviar_correo(
            ofertas_lista,
            plantilla=self.config.notificaciones.plantilla,
            fecha_actual=fecha_actual,
            destinatario=destinatario,
        )

    @staticmethod
    def _obtener_destinatario() -> str | None:
        import os

        return os.getenv("GMAIL_RECIPIENT")
