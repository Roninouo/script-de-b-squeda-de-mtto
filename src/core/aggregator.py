"""Orquestador de conectores.

Ejecuta los conectores en orden de prioridad (menor número = mayor prioridad):
- Prioridad 1-2: Conectores estables (computrabajo, occ)
- Prioridad 3-4: Conectores medios (jobrapido, bumeran)
- Prioridad 5+: Conectores con riesgo de bloqueo (indeed, empleo_gob_mx)
"""
from __future__ import annotations

from importlib import import_module
from typing import Dict, Iterable, List, Tuple

from ..utils.logger import get_logger
from ..utils.config import Config
from .filters import JobFilter
from .models import JobOffer

logger = get_logger(__name__)


class Aggregator:
    def __init__(self, config: Config) -> None:
        self.config = config
        self.job_filter = JobFilter(config)
        # Almacena resultados por conector para diagnóstico
        self.resultados_por_conector: Dict[str, Tuple[int, str]] = {}

    def _cargar_conectores(self) -> List[Tuple[str, object, int]]:
        """Carga conectores y los ordena por prioridad."""
        conectores: List[Tuple[str, object, int]] = []
        for nombre in self.config.plataformas_activas:
            modulo_nombre = f"src.connectors.{nombre}"
            try:
                modulo = import_module(modulo_nombre)
                conector = getattr(modulo, "Connector")()
                # Obtener prioridad del conector (default: 10)
                prioridad = getattr(conector, "PRIORIDAD", 10)
                conectores.append((nombre, conector, prioridad))
                logger.debug(f"Conector {nombre} cargado con prioridad {prioridad}")
            except Exception as exc:  # noqa: BLE001
                logger.error(f"No se pudo cargar el conector {nombre}: {exc}")
                self.resultados_por_conector[nombre] = (0, f"Error al cargar: {exc}")
        
        # Ordenar por prioridad (menor número = más prioritario)
        conectores.sort(key=lambda x: x[2])
        logger.info(f"Orden de ejecución: {[c[0] for c in conectores]}")
        return conectores

    def recolectar(self) -> List[JobOffer]:
        conectores = self._cargar_conectores()
        ofertas: List[JobOffer] = []
        self.resultados_por_conector = {}
        
        for nombre, conector, prioridad in conectores:
            try:
                logger.info(f"Consultando conector: {nombre} (prioridad {prioridad})")
                resultados: Iterable[JobOffer] = conector.buscar(self.config)
                resultados_lista = list(resultados)
                ofertas.extend(resultados_lista)
                self.resultados_por_conector[nombre] = (len(resultados_lista), "OK")
                logger.info(f"{nombre}: {len(resultados_lista)} ofertas encontradas")
            except Exception as exc:  # noqa: BLE001
                logger.error(f"Error al ejecutar conector {nombre}: {exc}")
                self.resultados_por_conector[nombre] = (0, f"Error: {exc}")
        
        logger.info(f"Total de ofertas recolectadas antes de filtros: {len(ofertas)}")
        filtradas = self.job_filter.filtrar(ofertas)
        deduplicadas = self._deduplicar(filtradas)
        logger.info(f"Total de ofertas después de filtros y deduplicación: {len(deduplicadas)}")
        return deduplicadas

    def get_estado_conectores(self) -> Dict[str, Tuple[int, str]]:
        """Devuelve el estado de la última ejecución por conector."""
        return self.resultados_por_conector

    @staticmethod
    def _deduplicar(ofertas: Iterable[JobOffer]) -> List[JobOffer]:
        vista: Dict[str, JobOffer] = {}
        for oferta in ofertas:
            vista[oferta.compute_id()] = oferta
        return list(vista.values())
