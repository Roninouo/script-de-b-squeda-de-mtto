"""Router para gestión de ofertas."""
from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from ..auth import require_auth
from ..schemas import OfertaResponse, OfertasListResponse, FiltrosOfertas

router = APIRouter(prefix="/ofertas", tags=["Ofertas"])

# Ruta por defecto de la base de datos
DB_PATH = Path("data/ofertas.db")


def get_db_path() -> Path:
    """Obtiene la ruta de la base de datos."""
    return DB_PATH


def _row_to_oferta(row: tuple, columns: list[str]) -> dict:
    """Convierte una fila de SQLite a diccionario."""
    data = dict(zip(columns, row))
    # Convertir fechas
    if data.get("fecha_publicacion"):
        try:
            data["fecha_publicacion"] = datetime.fromisoformat(data["fecha_publicacion"])
        except (ValueError, TypeError):
            data["fecha_publicacion"] = None
    if data.get("scraped_at"):
        try:
            data["scraped_at"] = datetime.fromisoformat(data["scraped_at"])
        except (ValueError, TypeError):
            data["scraped_at"] = datetime.now()
    return data


@router.get("", response_model=OfertasListResponse)
async def listar_ofertas(
    pagina: int = Query(1, ge=1, description="Número de página"),
    por_pagina: int = Query(20, ge=1, le=100, description="Ofertas por página"),
    fuente: Optional[str] = Query(None, description="Filtrar por fuente"),
    ubicacion: Optional[str] = Query(None, description="Filtrar por ubicación"),
    salario_min: Optional[float] = Query(None, description="Salario mínimo"),
    fecha_desde: Optional[str] = Query(None, description="Fecha desde (ISO format)"),
    busqueda: Optional[str] = Query(None, description="Búsqueda en título/empresa"),
    _auth: bool = Depends(require_auth),
) -> OfertasListResponse:
    """
    Lista ofertas con paginación y filtros.
    
    Requiere autenticación via Bearer token o Basic auth con PIN.
    """
    db_path = get_db_path()
    if not db_path.exists():
        return OfertasListResponse(
            ofertas=[],
            total=0,
            pagina=pagina,
            por_pagina=por_pagina,
            total_paginas=0,
        )
    
    # Construir query con filtros
    where_clauses = []
    params = []
    
    if fuente:
        where_clauses.append("fuente = ?")
        params.append(fuente)
    
    if ubicacion:
        where_clauses.append("ubicacion LIKE ?")
        params.append(f"%{ubicacion}%")
    
    if salario_min is not None:
        where_clauses.append("(salario_min >= ? OR salario_min IS NULL)")
        params.append(salario_min)
    
    if fecha_desde:
        where_clauses.append("scraped_at >= ?")
        params.append(fecha_desde)
    
    if busqueda:
        where_clauses.append("(titulo LIKE ? OR empresa LIKE ?)")
        params.extend([f"%{busqueda}%", f"%{busqueda}%"])
    
    where_sql = " AND ".join(where_clauses) if where_clauses else "1=1"
    
    with sqlite3.connect(db_path) as conn:
        # Obtener total
        count_query = f"SELECT COUNT(*) FROM ofertas WHERE {where_sql}"
        total = conn.execute(count_query, params).fetchone()[0]
        
        # Obtener ofertas paginadas
        offset = (pagina - 1) * por_pagina
        query = f"""
            SELECT id, titulo, empresa, url, fuente, ubicacion, modalidad,
                   tipo_contrato, seniority, salario_min, salario_max, moneda,
                   fecha_publicacion, descripcion_resumen, scraped_at
            FROM ofertas
            WHERE {where_sql}
            ORDER BY scraped_at DESC
            LIMIT ? OFFSET ?
        """
        cursor = conn.execute(query, params + [por_pagina, offset])
        columns = [desc[0] for desc in cursor.description]
        rows = cursor.fetchall()
    
    ofertas = [OfertaResponse(**_row_to_oferta(row, columns)) for row in rows]
    total_paginas = (total + por_pagina - 1) // por_pagina if total > 0 else 0
    
    return OfertasListResponse(
        ofertas=ofertas,
        total=total,
        pagina=pagina,
        por_pagina=por_pagina,
        total_paginas=total_paginas,
    )


@router.get("/{oferta_id}", response_model=OfertaResponse)
async def obtener_oferta(
    oferta_id: str,
    _auth: bool = Depends(require_auth),
) -> OfertaResponse:
    """Obtiene una oferta por su ID."""
    db_path = get_db_path()
    if not db_path.exists():
        raise HTTPException(status_code=404, detail="Base de datos no encontrada")
    
    with sqlite3.connect(db_path) as conn:
        query = """
            SELECT id, titulo, empresa, url, fuente, ubicacion, modalidad,
                   tipo_contrato, seniority, salario_min, salario_max, moneda,
                   fecha_publicacion, descripcion_resumen, scraped_at
            FROM ofertas
            WHERE id = ?
        """
        cursor = conn.execute(query, (oferta_id,))
        columns = [desc[0] for desc in cursor.description]
        row = cursor.fetchone()
    
    if not row:
        raise HTTPException(status_code=404, detail="Oferta no encontrada")
    
    return OfertaResponse(**_row_to_oferta(row, columns))


@router.get("/fuentes/lista", response_model=list[str])
async def listar_fuentes(
    _auth: bool = Depends(require_auth),
) -> list[str]:
    """Lista todas las fuentes disponibles."""
    db_path = get_db_path()
    if not db_path.exists():
        return []
    
    with sqlite3.connect(db_path) as conn:
        cursor = conn.execute("SELECT DISTINCT fuente FROM ofertas ORDER BY fuente")
        return [row[0] for row in cursor.fetchall()]


@router.delete("/{oferta_id}", response_model=dict)
async def eliminar_oferta(
    oferta_id: str,
    _auth: bool = Depends(require_auth),
) -> dict:
    """Elimina una oferta por su ID."""
    db_path = get_db_path()
    if not db_path.exists():
        raise HTTPException(status_code=404, detail="Base de datos no encontrada")
    
    with sqlite3.connect(db_path) as conn:
        cursor = conn.execute("DELETE FROM ofertas WHERE id = ?", (oferta_id,))
        conn.commit()
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Oferta no encontrada")
    
    return {"mensaje": "Oferta eliminada correctamente", "id": oferta_id}
