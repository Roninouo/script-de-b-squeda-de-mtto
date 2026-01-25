"""Esquemas Pydantic para la API REST."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    """Solicitud de login con PIN."""
    pin: str = Field(..., min_length=4, description="PIN de acceso")


class LoginResponse(BaseModel):
    """Respuesta de login exitoso."""
    token: str
    expires_at: datetime
    message: str = "Login exitoso"


class OfertaResponse(BaseModel):
    """Esquema de una oferta de trabajo."""
    id: str
    titulo: str
    empresa: Optional[str]
    url: str
    fuente: str
    ubicacion: Optional[str]
    modalidad: Optional[str]
    tipo_contrato: Optional[str]
    seniority: Optional[str]
    salario_min: Optional[float]
    salario_max: Optional[float]
    moneda: Optional[str]
    fecha_publicacion: Optional[datetime]
    descripcion_resumen: Optional[str]
    scraped_at: datetime

    class Config:
        from_attributes = True


class OfertasListResponse(BaseModel):
    """Respuesta paginada de ofertas."""
    ofertas: list[OfertaResponse]
    total: int
    pagina: int
    por_pagina: int
    total_paginas: int


class FiltrosOfertas(BaseModel):
    """Filtros para búsqueda de ofertas."""
    fuente: Optional[str] = None
    ubicacion: Optional[str] = None
    salario_min: Optional[float] = None
    fecha_desde: Optional[datetime] = None
    busqueda: Optional[str] = None


class BusquedaRequest(BaseModel):
    """Solicitud para ejecutar una búsqueda manual."""
    enviar_correo: bool = False


class BusquedaResponse(BaseModel):
    """Respuesta de búsqueda ejecutada."""
    ofertas_encontradas: int
    ofertas_nuevas: int
    tiempo_ejecucion_ms: float
    mensaje: str


class ConectorHealthResponse(BaseModel):
    """Estado de salud de un conector."""
    nombre: str
    funcionando: bool
    ofertas_encontradas: int
    tiempo_respuesta_ms: float
    error: Optional[str]


class HealthResponse(BaseModel):
    """Respuesta de health check completo."""
    conectores: list[ConectorHealthResponse]
    conectores_activos: int
    total_conectores: int
    total_ofertas: int
    timestamp: datetime


class MetricaConector(BaseModel):
    """Métrica de rendimiento de un conector."""
    conector: str
    fecha: datetime
    duracion_ms: float
    ofertas_encontradas: int
    ofertas_despues_filtro: int
    errores: int
    exitoso: bool


class EstadisticasResponse(BaseModel):
    """Estadísticas generales del sistema."""
    total_ofertas: int
    ofertas_ultima_semana: int
    ofertas_por_fuente: dict[str, int]
    ofertas_por_dia: list[dict[str, Any]]
    promedio_salario_min: Optional[float]
    promedio_salario_max: Optional[float]
    conectores_activos: int
    ultima_busqueda: Optional[datetime]
    metricas_recientes: list[MetricaConector]


class ConfigResponse(BaseModel):
    """Configuración actual (solo lectura)."""
    palabras_clave_incluir: list[str]
    palabras_clave_excluir: list[str]
    ubicaciones: list[str]
    salario_minimo: float
    moneda: str
    plataformas_activas: list[str]
    limite_por_fuente: int
    hora_programada: str


class MensajeResponse(BaseModel):
    """Respuesta genérica con mensaje."""
    mensaje: str
    exito: bool = True
