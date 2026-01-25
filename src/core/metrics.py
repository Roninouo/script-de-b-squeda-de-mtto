"""Sistema de recolección de métricas de rendimiento."""
from __future__ import annotations

import sqlite3
import time
from dataclasses import dataclass, field
from datetime import datetime, UTC
from pathlib import Path
from typing import Optional

from ..utils.logger import get_logger

logger = get_logger(__name__)

METRICS_DB_PATH = Path("data/metricas.db")


@dataclass
class ScrapingMetric:
    """Métrica de una ejecución de scraping."""
    conector: str
    timestamp: datetime = field(default_factory=lambda: datetime.now(UTC))
    duracion_ms: float = 0.0
    ofertas_encontradas: int = 0
    ofertas_despues_filtro: int = 0
    errores: int = 0
    error_mensaje: Optional[str] = None
    exitoso: bool = True


class MetricsCollector:
    """Recolector y almacenador de métricas de scraping."""
    
    def __init__(self, ruta_db: Path = METRICS_DB_PATH) -> None:
        self.ruta_db = ruta_db
        self._ensure_db()
    
    def _ensure_db(self) -> None:
        """Crea la base de datos y tabla si no existen."""
        self.ruta_db.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.ruta_db) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS metricas_scraping (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    conector TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    duracion_ms REAL NOT NULL,
                    ofertas_encontradas INTEGER NOT NULL,
                    ofertas_despues_filtro INTEGER NOT NULL,
                    errores INTEGER NOT NULL,
                    error_mensaje TEXT,
                    exitoso INTEGER NOT NULL
                )
            """)
            # Índices para consultas frecuentes
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_metricas_conector 
                ON metricas_scraping(conector)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_metricas_timestamp 
                ON metricas_scraping(timestamp)
            """)
            conn.commit()
    
    def registrar(self, metrica: ScrapingMetric) -> None:
        """Registra una métrica en la base de datos."""
        with sqlite3.connect(self.ruta_db) as conn:
            conn.execute(
                """
                INSERT INTO metricas_scraping (
                    conector, timestamp, duracion_ms, ofertas_encontradas,
                    ofertas_despues_filtro, errores, error_mensaje, exitoso
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    metrica.conector,
                    metrica.timestamp.isoformat(),
                    metrica.duracion_ms,
                    metrica.ofertas_encontradas,
                    metrica.ofertas_despues_filtro,
                    metrica.errores,
                    metrica.error_mensaje,
                    int(metrica.exitoso),
                ),
            )
            conn.commit()
        logger.debug(f"Métrica registrada: {metrica.conector} - {metrica.ofertas_encontradas} ofertas")
    
    def obtener_metricas_recientes(self, limite: int = 100) -> list[ScrapingMetric]:
        """Obtiene las métricas más recientes."""
        with sqlite3.connect(self.ruta_db) as conn:
            cursor = conn.execute(
                """
                SELECT conector, timestamp, duracion_ms, ofertas_encontradas,
                       ofertas_despues_filtro, errores, error_mensaje, exitoso
                FROM metricas_scraping
                ORDER BY timestamp DESC
                LIMIT ?
                """,
                (limite,),
            )
            return [
                ScrapingMetric(
                    conector=row[0],
                    timestamp=datetime.fromisoformat(row[1]),
                    duracion_ms=row[2],
                    ofertas_encontradas=row[3],
                    ofertas_despues_filtro=row[4],
                    errores=row[5],
                    error_mensaje=row[6],
                    exitoso=bool(row[7]),
                )
                for row in cursor.fetchall()
            ]
    
    def obtener_tasa_exito_por_conector(self, dias: int = 30) -> dict[str, float]:
        """Calcula la tasa de éxito por conector en los últimos N días."""
        with sqlite3.connect(self.ruta_db) as conn:
            cursor = conn.execute(
                """
                SELECT conector, 
                       SUM(exitoso) * 100.0 / COUNT(*) as tasa_exito
                FROM metricas_scraping
                WHERE timestamp >= datetime('now', ?)
                GROUP BY conector
                """,
                (f"-{dias} days",),
            )
            return {row[0]: round(row[1], 2) for row in cursor.fetchall()}
    
    def obtener_ofertas_por_dia(self, dias: int = 30) -> list[dict]:
        """Obtiene el conteo de ofertas por día."""
        with sqlite3.connect(self.ruta_db) as conn:
            cursor = conn.execute(
                """
                SELECT DATE(timestamp) as fecha,
                       conector,
                       SUM(ofertas_encontradas) as total
                FROM metricas_scraping
                WHERE timestamp >= datetime('now', ?)
                GROUP BY DATE(timestamp), conector
                ORDER BY fecha
                """,
                (f"-{dias} days",),
            )
            return [
                {"fecha": row[0], "conector": row[1], "ofertas": row[2]}
                for row in cursor.fetchall()
            ]
    
    def obtener_promedio_duracion(self, dias: int = 7) -> dict[str, float]:
        """Obtiene el tiempo promedio de ejecución por conector."""
        with sqlite3.connect(self.ruta_db) as conn:
            cursor = conn.execute(
                """
                SELECT conector, AVG(duracion_ms) as promedio_ms
                FROM metricas_scraping
                WHERE timestamp >= datetime('now', ?) AND exitoso = 1
                GROUP BY conector
                """,
                (f"-{dias} days",),
            )
            return {row[0]: round(row[1], 2) for row in cursor.fetchall()}
    
    def limpiar_metricas_antiguas(self, dias_retener: int = 90) -> int:
        """Elimina métricas más antiguas que N días. Retorna cantidad eliminada."""
        with sqlite3.connect(self.ruta_db) as conn:
            cursor = conn.execute(
                """
                DELETE FROM metricas_scraping
                WHERE timestamp < datetime('now', ?)
                """,
                (f"-{dias_retener} days",),
            )
            conn.commit()
            return cursor.rowcount


class MetricsTimer:
    """Context manager para medir tiempo de ejecución."""
    
    def __init__(self, conector: str, collector: Optional[MetricsCollector] = None):
        self.conector = conector
        self.collector = collector or MetricsCollector()
        self.metrica = ScrapingMetric(conector=conector)
        self._start_time: float = 0
    
    def __enter__(self) -> "MetricsTimer":
        self._start_time = time.perf_counter()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        duracion = (time.perf_counter() - self._start_time) * 1000
        self.metrica.duracion_ms = duracion
        
        if exc_type is not None:
            self.metrica.exitoso = False
            self.metrica.errores = 1
            self.metrica.error_mensaje = str(exc_val)
        
        self.collector.registrar(self.metrica)
    
    def set_ofertas(self, encontradas: int, despues_filtro: int = 0) -> None:
        """Establece el conteo de ofertas."""
        self.metrica.ofertas_encontradas = encontradas
        self.metrica.ofertas_despues_filtro = despues_filtro
    
    def add_error(self, mensaje: str) -> None:
        """Registra un error (sin marcar como fallido completamente)."""
        self.metrica.errores += 1
        if self.metrica.error_mensaje:
            self.metrica.error_mensaje += f"; {mensaje}"
        else:
            self.metrica.error_mensaje = mensaje
