"""Router para estadísticas y métricas."""
from __future__ import annotations

import sqlite3
from collections import defaultdict
from datetime import datetime, timedelta, UTC
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends

from ..auth import require_auth
from ..schemas import EstadisticasResponse, MetricaConector, ConfigResponse
from ...utils.config import load_config

router = APIRouter(prefix="/stats", tags=["Estadísticas"])

DB_PATH = Path("data/ofertas.db")
METRICS_DB_PATH = Path("data/metricas.db")


def get_config_path() -> Path:
    """Obtiene la ruta del archivo de configuración."""
    return Path("config/default_config.yaml")


@router.get("", response_model=EstadisticasResponse)
async def obtener_estadisticas(
    _auth: bool = Depends(require_auth),
) -> EstadisticasResponse:
    """Obtiene estadísticas generales del sistema."""
    stats = {
        "total_ofertas": 0,
        "ofertas_ultima_semana": 0,
        "ofertas_por_fuente": {},
        "ofertas_por_dia": [],
        "promedio_salario_min": None,
        "promedio_salario_max": None,
        "conectores_activos": 0,
        "ultima_busqueda": None,
        "metricas_recientes": [],
    }
    
    if not DB_PATH.exists():
        return EstadisticasResponse(**stats)
    
    hace_una_semana = (datetime.now(UTC) - timedelta(days=7)).isoformat()
    
    with sqlite3.connect(DB_PATH) as conn:
        # Total ofertas
        stats["total_ofertas"] = conn.execute(
            "SELECT COUNT(*) FROM ofertas"
        ).fetchone()[0]
        
        # Ofertas última semana
        stats["ofertas_ultima_semana"] = conn.execute(
            "SELECT COUNT(*) FROM ofertas WHERE scraped_at >= ?",
            (hace_una_semana,)
        ).fetchone()[0]
        
        # Ofertas por fuente
        cursor = conn.execute(
            "SELECT fuente, COUNT(*) FROM ofertas GROUP BY fuente"
        )
        stats["ofertas_por_fuente"] = dict(cursor.fetchall())
        
        # Ofertas por día (últimos 30 días)
        cursor = conn.execute("""
            SELECT DATE(scraped_at) as fecha, COUNT(*) as cantidad
            FROM ofertas
            WHERE scraped_at >= DATE('now', '-30 days')
            GROUP BY DATE(scraped_at)
            ORDER BY fecha
        """)
        stats["ofertas_por_dia"] = [
            {"fecha": row[0], "cantidad": row[1]}
            for row in cursor.fetchall()
        ]
        
        # Promedios de salario
        cursor = conn.execute("""
            SELECT AVG(salario_min), AVG(salario_max)
            FROM ofertas
            WHERE salario_min IS NOT NULL OR salario_max IS NOT NULL
        """)
        row = cursor.fetchone()
        if row:
            stats["promedio_salario_min"] = row[0]
            stats["promedio_salario_max"] = row[1]
        
        # Última búsqueda
        cursor = conn.execute(
            "SELECT MAX(scraped_at) FROM ofertas"
        )
        row = cursor.fetchone()
        if row and row[0]:
            try:
                stats["ultima_busqueda"] = datetime.fromisoformat(row[0])
            except (ValueError, TypeError):
                pass
    
    # Conectores activos desde config
    try:
        config = load_config(get_config_path())
        stats["conectores_activos"] = len(config.plataformas_activas)
    except Exception:
        pass
    
    # Métricas recientes (si existe la tabla)
    stats["metricas_recientes"] = _obtener_metricas_recientes()
    
    return EstadisticasResponse(**stats)


def _obtener_metricas_recientes() -> list[MetricaConector]:
    """Obtiene las métricas más recientes de cada conector."""
    if not METRICS_DB_PATH.exists():
        return []
    
    try:
        with sqlite3.connect(METRICS_DB_PATH) as conn:
            # Verificar si existe la tabla
            cursor = conn.execute("""
                SELECT name FROM sqlite_master 
                WHERE type='table' AND name='metricas_scraping'
            """)
            if not cursor.fetchone():
                return []
            
            # Obtener última métrica de cada conector
            cursor = conn.execute("""
                SELECT conector, timestamp, duracion_ms, ofertas_encontradas,
                       ofertas_despues_filtro, errores, exitoso
                FROM metricas_scraping
                WHERE timestamp IN (
                    SELECT MAX(timestamp) FROM metricas_scraping GROUP BY conector
                )
                ORDER BY timestamp DESC
                LIMIT 10
            """)
            
            return [
                MetricaConector(
                    conector=row[0],
                    fecha=datetime.fromisoformat(row[1]),
                    duracion_ms=row[2],
                    ofertas_encontradas=row[3],
                    ofertas_despues_filtro=row[4],
                    errores=row[5],
                    exitoso=bool(row[6]),
                )
                for row in cursor.fetchall()
            ]
    except Exception:
        return []


@router.get("/config", response_model=ConfigResponse)
async def obtener_config(
    _auth: bool = Depends(require_auth),
) -> ConfigResponse:
    """Obtiene la configuración actual (solo lectura)."""
    config = load_config(get_config_path())
    
    return ConfigResponse(
        palabras_clave_incluir=config.palabras_clave_incluir,
        palabras_clave_excluir=config.palabras_clave_excluir,
        ubicaciones=config.ubicaciones,
        salario_minimo=config.salario_minimo,
        moneda=config.moneda,
        plataformas_activas=config.plataformas_activas,
        limite_por_fuente=config.limite_por_fuente,
        hora_programada=f"{config.frecuencia_diaria.hora:02d}:{config.frecuencia_diaria.minuto:02d}",
    )


@router.get("/fuentes-detalle", response_model=list[dict[str, Any]])
async def detalle_por_fuente(
    _auth: bool = Depends(require_auth),
) -> list[dict[str, Any]]:
    """Obtiene estadísticas detalladas por fuente."""
    if not DB_PATH.exists():
        return []
    
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.execute("""
            SELECT 
                fuente,
                COUNT(*) as total,
                AVG(salario_min) as promedio_salario,
                MIN(scraped_at) as primera_oferta,
                MAX(scraped_at) as ultima_oferta
            FROM ofertas
            GROUP BY fuente
            ORDER BY total DESC
        """)
        
        return [
            {
                "fuente": row[0],
                "total_ofertas": row[1],
                "promedio_salario": row[2],
                "primera_oferta": row[3],
                "ultima_oferta": row[4],
            }
            for row in cursor.fetchall()
        ]
