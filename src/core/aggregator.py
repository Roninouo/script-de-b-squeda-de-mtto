"""Orquestador de conectores."""
from __future__ import annotations

from importlib import import_module
from typing import Dict, Iterable, List

from ..utils.logger import get_logger
from ..utils.config import Config
from .filters import JobFilter
from .models import JobOffer

logger = get_logger(__name__)


class Aggregator:
    def __init__(self, config: Config) -> None:
        self.config = config
        self.job_filter = JobFilter(config)

    def _cargar_conectores(self) -> Dict[str, object]:
        conectores: Dict[str, object] = {}
        for nombre in self.config.plataformas_activas:
            modulo_nombre = f"src.connectors.{nombre}"
            try:
                modulo = import_module(modulo_nombre)
                conector = getattr(modulo, "Connector")()
                conectores[nombre] = conector
            except Exception as exc:  # noqa: BLE001
                logger.error(f"No se pudo cargar el conector {nombre}: {exc}")
        return conectores

    def recolectar(self) -> List[JobOffer]:
        conectores = self._cargar_conectores()
        ofertas: List[JobOffer] = []
        for nombre, conector in conectores.items():
            try:
                logger.info(f"Consultando conector: {nombre}")
                resultados: Iterable[JobOffer] = conector.buscar(self.config)
                ofertas.extend(resultados)
            except Exception as exc:  # noqa: BLE001
                logger.error(f"Error al ejecutar conector {nombre}: {exc}")
        logger.info(f"Total de ofertas recolectadas antes de filtros: {len(ofertas)}")
        filtradas = self.job_filter.filtrar(ofertas)
        deduplicadas = self._deduplicar(filtradas)
        logger.info(f"Total de ofertas después de filtros y deduplicación: {len(deduplicadas)}")
        return deduplicadas

    @staticmethod
    def _deduplicar(ofertas: Iterable[JobOffer]) -> List[JobOffer]:
        vista: Dict[str, JobOffer] = {}
        for oferta in ofertas:
            vista[oferta.compute_id()] = oferta
        return list(vista.values())
