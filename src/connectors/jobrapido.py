"""Conector para Jobrapido México.

Conector de prioridad media - agregador de ofertas.

Selectores actualizados 2025-01: Jobrapido usa clases .result-item con
subelementos .result-item__title, .result-item__company-label, .result-item__location-label.
"""
from __future__ import annotations

import re
from datetime import datetime, timedelta, UTC
from typing import Iterable, List, Optional
from pathlib import Path

from bs4 import BeautifulSoup

from ..core.models import JobOffer
from ..utils.config import Config
from ..utils.logger import get_logger
from .base import BaseConnector

logger = get_logger(__name__)


class Connector(BaseConnector):
    nombre = "jobrapido"
    BASE_URL = "https://mx.jobrapido.com/"
    PRIORIDAD = 3  # Prioridad media - agregador

    def _parsear_fecha(self, texto: str) -> Optional[datetime]:
        """Convierte texto de fecha relativa a datetime."""
        if not texto:
            return None
        texto_lower = texto.lower().strip()
        
        if any(x in texto_lower for x in ["hoy", "today", "just", "nueva", "new"]):
            return datetime.now(UTC)
        if any(x in texto_lower for x in ["ayer", "yesterday"]):
            return datetime.now(UTC) - timedelta(days=1)
        
        # Hace X días/horas
        match = re.search(r"hace\s+(\d+)\s*(día|dias|días|hora|horas|h)", texto_lower)
        if match:
            cantidad = int(match.group(1))
            unidad = match.group(2)
            if "hora" in unidad or unidad == "h":
                return datetime.now(UTC) - timedelta(hours=cantidad)
            return datetime.now(UTC) - timedelta(days=cantidad)
        
        # X days/hours ago
        match = re.search(r"(\d+)\s*(day|days|hour|hours|h|d)\s*ago", texto_lower)
        if match:
            cantidad = int(match.group(1))
            unidad = match.group(2)
            if "hour" in unidad or unidad == "h":
                return datetime.now(UTC) - timedelta(hours=cantidad)
            return datetime.now(UTC) - timedelta(days=cantidad)
        
        return None

    def buscar(self, config: Config) -> Iterable[JobOffer]:
        ofertas: List[JobOffer] = []
        # Construir query desde palabras clave configuradas
        keyword = config.palabras_clave_incluir[0] if config.palabras_clave_incluir else "mantenimiento"
        page = 1
        while len(ofertas) < config.limite_por_fuente:
            params = {
                "w": keyword,
                "l": "México",
                "p": page,
            }
            try:
                respuesta = self._get(self.BASE_URL, params=params)
            except Exception as e:
                logger.warning(f"Jobrapido página {page} falló: {e}")
                break
            soup = BeautifulSoup(respuesta.text, "lxml")
            # Snapshot de la primera página para depuración
            if page == 1:
                try:
                    snapshot_dir = Path("logs") / "snapshots"
                    snapshot_dir.mkdir(parents=True, exist_ok=True)
                    (snapshot_dir / f"jobrapido_page_{page}.html").write_text(respuesta.text, encoding="utf-8")
                except Exception:
                    pass
            # Selectores actualizados: .result-item es el contenedor principal
            cards = soup.select("div.result-item, article.result-item")
            if not cards:
                logger.debug(f"Jobrapido: no hay más resultados en página {page}")
                break
            for card in cards:
                if len(ofertas) >= config.limite_por_fuente:
                    break
                # Título: puede estar en .result-item__title o h2/a
                titulo_el = card.select_one(".result-item__title") or card.select_one("h2 a")
                # Empresa: .result-item__company-label o fallback a selectores antiguos
                empresa_el = card.select_one(".result-item__company-label") or card.select_one("span.company")
                # Ubicación: .result-item__location-label o fallback
                ubicacion_el = card.select_one(".result-item__location-label") or card.select_one("span.location")
                # Link: buscar en .result-item__link o en el título
                link_el = card.select_one("a.result-item__link") or card.select_one("a[href*='/empleo/']")
                # Fecha: buscar en varios elementos
                fecha_el = card.select_one(".result-item__date, span.date, span.time, small")

                if not titulo_el:
                    continue

                url = ""
                if link_el:
                    url = link_el.get("href") or ""
                elif titulo_el.name == "a":
                    url = titulo_el.get("href") or ""
                
                if url and not url.startswith("http"):
                    url = f"https://mx.jobrapido.com{url}"

                # Extraer fecha de publicación
                fecha_publicacion = None
                if fecha_el:
                    fecha_publicacion = self._parsear_fecha(fecha_el.text)
                if not fecha_publicacion:
                    # Buscar en texto general de la card
                    card_text = card.get_text(" ", strip=True)
                    fecha_publicacion = self._parsear_fecha(card_text)
                if not fecha_publicacion:
                    fecha_publicacion = datetime.now(UTC)  # Ofertas visibles son recientes

                oferta = JobOffer(
                    titulo=self._limpiar_texto(titulo_el.text),
                    empresa=self._limpiar_texto(empresa_el.text if empresa_el else ""),
                    url=url,
                    fuente=self.nombre,
                    ubicacion=self._limpiar_texto(ubicacion_el.text if ubicacion_el else "México"),
                    modalidad=None,
                    tipo_contrato=None,
                    seniority=None,
                    salario_min=None,
                    salario_max=None,
                    moneda=None,
                    fecha_publicacion=fecha_publicacion,
                    descripcion_resumen=None,
                    raw={},
                )
                ofertas.append(oferta)
            # siguiente página
            page += 1
        logger.info(f"Jobrapido devolvió {len(ofertas)} ofertas")
        return ofertas
