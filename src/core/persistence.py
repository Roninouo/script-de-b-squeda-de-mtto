"""Persistencia en SQLite y exportación a CSV."""
from __future__ import annotations

import csv
import json
import sqlite3
from pathlib import Path
from typing import Iterable, Set, Optional

import pandas as pd

from .models import JobOffer
from ..utils.logger import get_logger

logger = get_logger(__name__)


class PersistenceManager:
    def __init__(
        self,
        usar_sqlite: bool,
        ruta_sqlite: Path,
        exportar_csv: bool,
        ruta_csv: Path,
    ) -> None:
        self.usar_sqlite = usar_sqlite
        self.ruta_sqlite = ruta_sqlite
        self.exportar_csv = exportar_csv
        self.ruta_csv = ruta_csv
        if self.usar_sqlite:
            self._ensure_db()

    def _ensure_db(self) -> None:
        self.ruta_sqlite.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.ruta_sqlite) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS ofertas (
                    id TEXT PRIMARY KEY,
                    titulo TEXT,
                    empresa TEXT,
                    url TEXT,
                    fuente TEXT,
                    ubicacion TEXT,
                    modalidad TEXT,
                    tipo_contrato TEXT,
                    seniority TEXT,
                    salario_min REAL,
                    salario_max REAL,
                    moneda TEXT,
                    fecha_publicacion TEXT,
                    descripcion_resumen TEXT,
                    scraped_at TEXT,
                    raw_html TEXT
                )
                """
            )
            # Verificar si existe la columna raw_html, agregarla si no
            cursor = conn.execute("PRAGMA table_info(ofertas)")
            columnas = {row[1] for row in cursor.fetchall()}
            if "raw_html" not in columnas:
                conn.execute("ALTER TABLE ofertas ADD COLUMN raw_html TEXT")
                logger.info("Columna raw_html agregada a la tabla ofertas")
            conn.commit()

    def guardar(self, ofertas: Iterable[JobOffer]) -> None:
        ofertas_lista = list(ofertas)
        if self.usar_sqlite:
            self._guardar_sqlite(ofertas_lista)
        if self.exportar_csv:
            self._exportar_csv(ofertas_lista)

    def _guardar_sqlite(self, ofertas: list[JobOffer]) -> None:
        with sqlite3.connect(self.ruta_sqlite) as conn:
            filas = [
                (
                    oferta.compute_id(),
                    oferta.titulo,
                    oferta.empresa,
                    oferta.url,
                    oferta.fuente,
                    oferta.ubicacion,
                    oferta.modalidad,
                    oferta.tipo_contrato,
                    oferta.seniority,
                    oferta.salario_min,
                    oferta.salario_max,
                    oferta.moneda,
                    oferta.fecha_publicacion.isoformat() if oferta.fecha_publicacion else None,
                    oferta.descripcion_resumen,
                    oferta.scraped_at.isoformat(),
                    oferta.raw.get("html") if oferta.raw else None,
                )
                for oferta in ofertas
            ]
            conn.executemany(
                """
                INSERT OR REPLACE INTO ofertas (
                    id, titulo, empresa, url, fuente, ubicacion, modalidad,
                    tipo_contrato, seniority, salario_min, salario_max, moneda,
                    fecha_publicacion, descripcion_resumen, scraped_at, raw_html
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                filas,
            )
            conn.commit()
            logger.info(f"Se guardaron {len(filas)} ofertas en SQLite")

    def _exportar_csv(self, ofertas: list[JobOffer]) -> None:
        self.ruta_csv.parent.mkdir(parents=True, exist_ok=True)
        data = [
            {
                "id": oferta.compute_id(),
                "titulo": oferta.titulo,
                "empresa": oferta.empresa,
                "url": oferta.url,
                "fuente": oferta.fuente,
                "ubicacion": oferta.ubicacion,
                "modalidad": oferta.modalidad,
                "tipo_contrato": oferta.tipo_contrato,
                "seniority": oferta.seniority,
                "salario_min": oferta.salario_min,
                "salario_max": oferta.salario_max,
                "moneda": oferta.moneda,
                "fecha_publicacion": oferta.fecha_publicacion.isoformat()
                if oferta.fecha_publicacion
                else None,
                "descripcion_resumen": oferta.descripcion_resumen,
                "scraped_at": oferta.scraped_at.isoformat(),
            }
            for oferta in ofertas
        ]
        df = pd.DataFrame(data)
        df.to_csv(self.ruta_csv, index=False)
        logger.info(f"Se exportaron {len(ofertas)} ofertas a {self.ruta_csv}")

    def obtener_ids_existentes(self) -> Set[str]:
        """Obtiene los IDs de todas las ofertas ya guardadas en SQLite."""
        if not self.usar_sqlite or not self.ruta_sqlite.exists():
            return set()
        
        try:
            with sqlite3.connect(self.ruta_sqlite) as conn:
                cursor = conn.execute("SELECT id FROM ofertas")
                return {row[0] for row in cursor.fetchall()}
        except Exception as e:
            logger.warning(f"No se pudieron obtener IDs existentes: {e}")
            return set()

    def filtrar_nuevas(self, ofertas: Iterable[JobOffer]) -> list[JobOffer]:
        """Filtra solo las ofertas que no existen en la BD."""
        ids_existentes = self.obtener_ids_existentes()
        nuevas = [
            oferta for oferta in ofertas
            if oferta.compute_id() not in ids_existentes
        ]
        total = len(list(ofertas)) if hasattr(ofertas, '__len__') else "?"
        logger.info(f"Ofertas nuevas: {len(nuevas)} (de {total} totales)")
        return nuevas
