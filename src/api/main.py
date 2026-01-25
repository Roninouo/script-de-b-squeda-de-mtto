"""Aplicación FastAPI principal."""
from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from .routers import (
    ofertas_router,
    busqueda_router,
    health_router,
    stats_router,
    auth_router,
)


def crear_app() -> FastAPI:
    """Crea y configura la aplicación FastAPI."""
    app = FastAPI(
        title="Buscador de Ofertas de Trabajo",
        description="""
API REST para el sistema de búsqueda automatizada de ofertas de trabajo
de mantenimiento en México.

## Autenticación

La API utiliza autenticación por PIN. Para obtener un token:

1. POST `/api/auth/login` con `{"pin": "1234"}` (PIN por defecto)
2. Usar el token en el header: `Authorization: Bearer <token>`

Alternativamente, usar Basic Auth con cualquier usuario y el PIN como contraseña.

## Endpoints principales

- **Ofertas**: Listar, filtrar y ver detalles de ofertas
- **Búsqueda**: Ejecutar búsquedas manuales
- **Health**: Verificar estado de conectores
- **Stats**: Estadísticas y métricas del sistema
        """,
        version="1.0.0",
        docs_url="/api/docs",
        redoc_url="/api/redoc",
        openapi_url="/api/openapi.json",
    )
    
    # CORS para desarrollo local con Angular
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:4200",  # Angular dev server
            "http://127.0.0.1:4200",
            "http://localhost:8000",
            "http://127.0.0.1:8000",
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Registrar routers
    app.include_router(auth_router, prefix="/api")
    app.include_router(ofertas_router, prefix="/api")
    app.include_router(busqueda_router, prefix="/api")
    app.include_router(health_router, prefix="/api")
    app.include_router(stats_router, prefix="/api")
    
    # Servir frontend Angular compilado (en producción)
    frontend_dist = Path("frontend/dist/buscador-ofertas/browser")
    assets_dir = frontend_dist / "assets"
    if frontend_dist.exists() and assets_dir.exists():
        app.mount(
            "/assets",
            StaticFiles(directory=assets_dir),
            name="assets",
        )
        
        @app.get("/")
        async def serve_frontend():
            return FileResponse(frontend_dist / "index.html")
        
        @app.get("/{full_path:path}")
        async def serve_frontend_routes(full_path: str):
            # Si es una ruta de API, dejar pasar
            if full_path.startswith("api/"):
                return None
            # Para rutas de Angular, servir index.html
            file_path = frontend_dist / full_path
            if file_path.exists() and file_path.is_file():
                return FileResponse(file_path)
            return FileResponse(frontend_dist / "index.html")
    
    @app.get("/api")
    async def api_root():
        """Endpoint raíz de la API."""
        return {
            "mensaje": "Bienvenido a la API del Buscador de Ofertas",
            "version": "1.0.0",
            "docs": "/api/docs",
            "health": "/api/health/rapido",
        }
    
    return app


# Instancia global para uvicorn
app = crear_app()
