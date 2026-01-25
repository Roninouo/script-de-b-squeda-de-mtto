"""Health checks para verificar el estado de los conectores."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, UTC
from importlib import import_module
from typing import Dict, List, Optional

from ..utils.config import Config
from ..utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class ConnectorHealth:
    """Estado de salud de un conector."""
    nombre: str
    funcionando: bool
    ofertas_encontradas: int
    ultimo_check: datetime
    error: Optional[str] = None
    tiempo_respuesta_ms: float = 0.0


@dataclass
class HealthReport:
    """Reporte completo de salud del sistema."""
    timestamp: datetime
    conectores: List[ConnectorHealth] = field(default_factory=list)
    total_ofertas: int = 0
    conectores_activos: int = 0
    conectores_fallidos: int = 0

    def resumen(self) -> str:
        """Genera un resumen legible del estado de salud."""
        lineas = [
            f"=== Health Check - {self.timestamp.strftime('%Y-%m-%d %H:%M:%S')} ===",
            f"Conectores activos: {self.conectores_activos}/{len(self.conectores)}",
            f"Total ofertas encontradas: {self.total_ofertas}",
            "",
        ]
        for conn in self.conectores:
            estado = "✅" if conn.funcionando else "❌"
            lineas.append(
                f"  {estado} {conn.nombre}: {conn.ofertas_encontradas} ofertas "
                f"({conn.tiempo_respuesta_ms:.0f}ms)"
            )
            if conn.error:
                lineas.append(f"      Error: {conn.error}")
        return "\n".join(lineas)


class HealthChecker:
    """Verificador de salud para conectores de búsqueda de empleo."""

    def __init__(self, config: Config) -> None:
        self.config = config

    def verificar_conector(self, nombre: str) -> ConnectorHealth:
        """Verifica el estado de un conector específico."""
        import time
        
        inicio = time.perf_counter()
        try:
            modulo_nombre = f"src.connectors.{nombre}"
            modulo = import_module(modulo_nombre)
            conector = getattr(modulo, "Connector")()
            
            # Limitar a 5 ofertas para el health check
            config_limitada = self._crear_config_limitada()
            ofertas = list(conector.buscar(config_limitada))
            
            tiempo_ms = (time.perf_counter() - inicio) * 1000
            
            return ConnectorHealth(
                nombre=nombre,
                funcionando=len(ofertas) > 0,
                ofertas_encontradas=len(ofertas),
                ultimo_check=datetime.now(UTC),
                tiempo_respuesta_ms=tiempo_ms,
                error=None if ofertas else "No se encontraron ofertas",
            )
        except Exception as e:
            tiempo_ms = (time.perf_counter() - inicio) * 1000
            logger.error(f"Health check falló para {nombre}: {e}")
            return ConnectorHealth(
                nombre=nombre,
                funcionando=False,
                ofertas_encontradas=0,
                ultimo_check=datetime.now(UTC),
                tiempo_respuesta_ms=tiempo_ms,
                error=str(e),
            )

    def _crear_config_limitada(self) -> Config:
        """Crea una copia de la config con límite reducido para health checks."""
        # Crear una config shallow copy con límite bajo
        from dataclasses import replace
        
        # Solo necesitamos modificar el límite, creamos un objeto proxy simple
        class ConfigLimitada:
            def __init__(self, original: Config):
                self._original = original
                self.limite_por_fuente = 5  # Límite bajo para health check
            
            def __getattr__(self, name):
                return getattr(self._original, name)
        
        return ConfigLimitada(self.config)  # type: ignore

    def verificar_todos(self) -> HealthReport:
        """Verifica el estado de todos los conectores activos."""
        reporte = HealthReport(timestamp=datetime.now(UTC))
        
        for nombre in self.config.plataformas_activas:
            logger.info(f"Verificando conector: {nombre}")
            health = self.verificar_conector(nombre)
            reporte.conectores.append(health)
            
            if health.funcionando:
                reporte.conectores_activos += 1
                reporte.total_ofertas += health.ofertas_encontradas
            else:
                reporte.conectores_fallidos += 1
        
        return reporte

    def alertar_conectores_fallidos(self, reporte: HealthReport) -> List[str]:
        """Retorna lista de conectores que fallaron para alertar."""
        return [
            conn.nombre
            for conn in reporte.conectores
            if not conn.funcionando
        ]
