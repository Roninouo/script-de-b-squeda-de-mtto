"""Router para health checks de conectores."""
from __future__ import annotations

from datetime import datetime, UTC
from pathlib import Path

from fastapi import APIRouter, Depends

from ..auth import require_auth
from ..schemas import HealthResponse, ConectorHealthResponse
from ...utils.config import load_config
from ...core.health import HealthChecker

router = APIRouter(prefix="/health", tags=["Health"])


def get_config_path() -> Path:
    """Obtiene la ruta del archivo de configuración."""
    return Path("config/default_config.yaml")


@router.get("", response_model=HealthResponse)
async def health_check(
    _auth: bool = Depends(require_auth),
) -> HealthResponse:
    """
    Ejecuta health check de todos los conectores.
    
    ⚠️ Esta operación puede tardar varios segundos ya que
    verifica cada conector activo.
    """
    config = load_config(get_config_path())
    checker = HealthChecker(config)
    reporte = checker.verificar_todos()
    
    conectores = [
        ConectorHealthResponse(
            nombre=c.nombre,
            funcionando=c.funcionando,
            ofertas_encontradas=c.ofertas_encontradas,
            tiempo_respuesta_ms=c.tiempo_respuesta_ms,
            error=c.error,
        )
        for c in reporte.conectores
    ]
    
    return HealthResponse(
        conectores=conectores,
        conectores_activos=reporte.conectores_activos,
        total_conectores=len(conectores),
        total_ofertas=reporte.total_ofertas,
        timestamp=datetime.now(UTC),
    )


@router.get("/rapido", response_model=dict)
async def health_check_rapido() -> dict:
    """
    Health check rápido sin verificar conectores.
    
    No requiere autenticación. Útil para verificar que el
    servidor está corriendo.
    """
    return {
        "status": "ok",
        "timestamp": datetime.now(UTC).isoformat(),
        "servicio": "buscador-ofertas-api",
    }
