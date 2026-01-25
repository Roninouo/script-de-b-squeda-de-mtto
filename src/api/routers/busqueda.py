"""Router para ejecutar búsquedas."""
from __future__ import annotations

import time
from pathlib import Path

from fastapi import APIRouter, Depends, BackgroundTasks

from ..auth import require_auth
from ..schemas import BusquedaRequest, BusquedaResponse, MensajeResponse
from ...utils.config import load_config
from ...core.service import JobSearchService

router = APIRouter(prefix="/busqueda", tags=["Búsqueda"])

# Estado de búsqueda en progreso
_busqueda_en_progreso = False
_ultima_busqueda_resultado: dict | None = None


def get_config_path() -> Path:
    """Obtiene la ruta del archivo de configuración."""
    return Path("config/default_config.yaml")


async def _ejecutar_busqueda_background(enviar_correo: bool) -> None:
    """Ejecuta la búsqueda en background."""
    global _busqueda_en_progreso, _ultima_busqueda_resultado
    
    try:
        config = load_config(get_config_path())
        if not enviar_correo:
            from dataclasses import replace
            config = replace(
                config,
                notificaciones=replace(config.notificaciones, enviar_correo=False),
            )
        
        service = JobSearchService(config)
        
        inicio = time.time()
        ofertas = service.ejecutar_busqueda()
        tiempo_ms = (time.time() - inicio) * 1000
        
        if enviar_correo and ofertas:
            service.enviar_resultados(ofertas)
        
        _ultima_busqueda_resultado = {
            "ofertas_encontradas": len(ofertas),
            "tiempo_ejecucion_ms": tiempo_ms,
            "exitoso": True,
            "mensaje": f"Búsqueda completada: {len(ofertas)} ofertas encontradas",
        }
    except Exception as e:
        _ultima_busqueda_resultado = {
            "ofertas_encontradas": 0,
            "tiempo_ejecucion_ms": 0,
            "exitoso": False,
            "mensaje": f"Error en búsqueda: {str(e)}",
        }
    finally:
        _busqueda_en_progreso = False


@router.post("/ejecutar", response_model=MensajeResponse)
async def ejecutar_busqueda(
    request: BusquedaRequest,
    background_tasks: BackgroundTasks,
    _auth: bool = Depends(require_auth),
) -> MensajeResponse:
    """
    Ejecuta una búsqueda de ofertas en background.
    
    La búsqueda se ejecuta de forma asíncrona. Use el endpoint
    /busqueda/estado para verificar el progreso.
    """
    global _busqueda_en_progreso
    
    if _busqueda_en_progreso:
        return MensajeResponse(
            mensaje="Ya hay una búsqueda en progreso",
            exito=False,
        )
    
    _busqueda_en_progreso = True
    background_tasks.add_task(_ejecutar_busqueda_background, request.enviar_correo)
    
    return MensajeResponse(
        mensaje="Búsqueda iniciada en background",
        exito=True,
    )


@router.get("/estado", response_model=dict)
async def estado_busqueda(
    _auth: bool = Depends(require_auth),
) -> dict:
    """Obtiene el estado de la búsqueda actual o la última ejecutada."""
    return {
        "en_progreso": _busqueda_en_progreso,
        "ultimo_resultado": _ultima_busqueda_resultado,
    }


@router.post("/ejecutar-sincrono", response_model=BusquedaResponse)
async def ejecutar_busqueda_sincrono(
    request: BusquedaRequest,
    _auth: bool = Depends(require_auth),
) -> BusquedaResponse:
    """
    Ejecuta una búsqueda de forma síncrona (espera el resultado).
    
    ⚠️ Esta operación puede tardar varios minutos dependiendo
    de los conectores activos.
    """
    global _busqueda_en_progreso
    
    if _busqueda_en_progreso:
        return BusquedaResponse(
            ofertas_encontradas=0,
            ofertas_nuevas=0,
            tiempo_ejecucion_ms=0,
            mensaje="Ya hay una búsqueda en progreso",
        )
    
    _busqueda_en_progreso = True
    
    try:
        config = load_config(get_config_path())
        if not request.enviar_correo:
            from dataclasses import replace
            config = replace(
                config,
                notificaciones=replace(config.notificaciones, enviar_correo=False),
            )
        
        service = JobSearchService(config)
        
        inicio = time.time()
        ofertas = service.ejecutar_busqueda()
        tiempo_ms = (time.time() - inicio) * 1000
        
        if request.enviar_correo and ofertas:
            service.enviar_resultados(ofertas)
        
        return BusquedaResponse(
            ofertas_encontradas=len(ofertas),
            ofertas_nuevas=len(ofertas),  # TODO: calcular nuevas vs existentes
            tiempo_ejecucion_ms=tiempo_ms,
            mensaje=f"Búsqueda completada exitosamente",
        )
    except Exception as e:
        return BusquedaResponse(
            ofertas_encontradas=0,
            ofertas_nuevas=0,
            tiempo_ejecucion_ms=0,
            mensaje=f"Error: {str(e)}",
        )
    finally:
        _busqueda_en_progreso = False
