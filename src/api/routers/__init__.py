"""Routers de la API."""
from .ofertas import router as ofertas_router
from .busqueda import router as busqueda_router
from .health import router as health_router
from .stats import router as stats_router
from .auth import router as auth_router

__all__ = [
    "ofertas_router",
    "busqueda_router", 
    "health_router",
    "stats_router",
    "auth_router",
]
