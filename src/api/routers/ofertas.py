"""Router para gestión de ofertas."""
from __future__ import annotations

import csv
import sqlite3
import uuid
from datetime import datetime
from io import StringIO
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse

from ..auth import require_auth
from ..schemas import OfertaResponse, OfertasListResponse, FiltrosOfertas

router = APIRouter(prefix="/ofertas", tags=["Ofertas"])

# Directorio para exportaciones temporales
EXPORTS_DIR = Path("exports")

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


def _construir_filtros_sql(
    fuente: Optional[str] = None,
    ubicacion: Optional[str] = None,
    salario_min: Optional[float] = None,
    fecha_desde: Optional[str] = None,
    busqueda: Optional[str] = None,
    modalidad: Optional[str] = None,
    tipo_contrato: Optional[str] = None,
) -> tuple[str, list]:
    """Construye cláusulas WHERE y parámetros para filtros de ofertas."""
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
    
    if modalidad:
        where_clauses.append("modalidad = ?")
        params.append(modalidad)
    
    if tipo_contrato:
        where_clauses.append("tipo_contrato = ?")
        params.append(tipo_contrato)
    
    where_sql = " AND ".join(where_clauses) if where_clauses else "1=1"
    return where_sql, params


@router.get("/exportar/csv")
async def exportar_ofertas_csv(
    fuente: Optional[str] = Query(None, description="Filtrar por fuente"),
    ubicacion: Optional[str] = Query(None, description="Filtrar por ubicación"),
    salario_min: Optional[float] = Query(None, description="Salario mínimo"),
    fecha_desde: Optional[str] = Query(None, description="Fecha desde (ISO format)"),
    busqueda: Optional[str] = Query(None, description="Búsqueda en título/empresa"),
    modalidad: Optional[str] = Query(None, description="Filtrar por modalidad"),
    tipo_contrato: Optional[str] = Query(None, description="Filtrar por tipo de contrato"),
    _auth: bool = Depends(require_auth),
) -> StreamingResponse:
    """
    Exporta TODAS las ofertas a CSV con los filtros especificados.
    
    Incluye el enlace URL de cada oferta para consultarla directamente.
    Devuelve el archivo CSV como descarga directa.
    
    Requiere autenticación via Bearer token o Basic auth con PIN.
    """
    db_path = get_db_path()
    if not db_path.exists():
        raise HTTPException(status_code=404, detail="Base de datos no encontrada")
    
    # Construir filtros
    where_sql, params = _construir_filtros_sql(
        fuente=fuente,
        ubicacion=ubicacion,
        salario_min=salario_min,
        fecha_desde=fecha_desde,
        busqueda=busqueda,
        modalidad=modalidad,
        tipo_contrato=tipo_contrato,
    )
    
    # Obtener todas las ofertas sin paginación
    with sqlite3.connect(db_path) as conn:
        query = f"""
            SELECT id, titulo, empresa, url, fuente, ubicacion, modalidad,
                   tipo_contrato, seniority, salario_min, salario_max, moneda,
                   fecha_publicacion, descripcion_resumen, scraped_at
            FROM ofertas
            WHERE {where_sql}
            ORDER BY scraped_at DESC
        """
        cursor = conn.execute(query, params)
        columns = [desc[0] for desc in cursor.description]
        rows = cursor.fetchall()
    
    if not rows:
        raise HTTPException(status_code=404, detail="No se encontraron ofertas con los filtros especificados")
    
    # Crear CSV en memoria
    output = StringIO()
    writer = csv.writer(output)
    
    # Escribir encabezados
    writer.writerow(columns)
    
    # Escribir filas
    for row in rows:
        writer.writerow(row)
    
    # Preparar respuesta
    output.seek(0)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"ofertas_exportadas_{timestamp}.csv"
    
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={
            "Content-Disposition": f"attachment; filename={filename}",
            "X-Total-Ofertas": str(len(rows)),
        },
    )


@router.get("/exportar/info")
async def info_exportacion(
    fuente: Optional[str] = Query(None, description="Filtrar por fuente"),
    ubicacion: Optional[str] = Query(None, description="Filtrar por ubicación"),
    salario_min: Optional[float] = Query(None, description="Salario mínimo"),
    fecha_desde: Optional[str] = Query(None, description="Fecha desde (ISO format)"),
    busqueda: Optional[str] = Query(None, description="Búsqueda en título/empresa"),
    modalidad: Optional[str] = Query(None, description="Filtrar por modalidad"),
    tipo_contrato: Optional[str] = Query(None, description="Filtrar por tipo de contrato"),
    _auth: bool = Depends(require_auth),
) -> dict:
    """
    Obtiene información sobre la exportación antes de realizarla.
    
    Devuelve el número total de ofertas que se exportarían con los filtros dados
    y el link para descargar el CSV.
    """
    db_path = get_db_path()
    if not db_path.exists():
        return {"total_ofertas": 0, "filtros_aplicados": {}, "link_descarga": None}
    
    # Construir filtros
    where_sql, params = _construir_filtros_sql(
        fuente=fuente,
        ubicacion=ubicacion,
        salario_min=salario_min,
        fecha_desde=fecha_desde,
        busqueda=busqueda,
        modalidad=modalidad,
        tipo_contrato=tipo_contrato,
    )
    
    with sqlite3.connect(db_path) as conn:
        count_query = f"SELECT COUNT(*) FROM ofertas WHERE {where_sql}"
        total = conn.execute(count_query, params).fetchone()[0]
    
    # Construir link de descarga con los mismos filtros
    filtros_activos = {}
    query_params = []
    
    if fuente:
        filtros_activos["fuente"] = fuente
        query_params.append(f"fuente={fuente}")
    if ubicacion:
        filtros_activos["ubicacion"] = ubicacion
        query_params.append(f"ubicacion={ubicacion}")
    if salario_min is not None:
        filtros_activos["salario_min"] = salario_min
        query_params.append(f"salario_min={salario_min}")
    if fecha_desde:
        filtros_activos["fecha_desde"] = fecha_desde
        query_params.append(f"fecha_desde={fecha_desde}")
    if busqueda:
        filtros_activos["busqueda"] = busqueda
        query_params.append(f"busqueda={busqueda}")
    if modalidad:
        filtros_activos["modalidad"] = modalidad
        query_params.append(f"modalidad={modalidad}")
    if tipo_contrato:
        filtros_activos["tipo_contrato"] = tipo_contrato
        query_params.append(f"tipo_contrato={tipo_contrato}")
    
    query_string = "&".join(query_params)
    link_base = "/api/ofertas/exportar/csv"
    link_descarga = f"{link_base}?{query_string}" if query_string else link_base
    
    return {
        "total_ofertas": total,
        "filtros_aplicados": filtros_activos,
        "link_descarga": link_descarga,
    }

