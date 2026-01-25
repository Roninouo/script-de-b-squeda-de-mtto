"""Conector para OCC Mundial.

Conector estable y prioritario - buena fuente de ofertas en México.
"""
from __future__ import annotations

from datetime import UTC, datetime, timedelta
import re
from pathlib import Path
from typing import Iterable, List, Optional

from bs4 import BeautifulSoup

from ..core.models import JobOffer
from ..utils.config import Config
from ..utils.logger import get_logger
from .base import BaseConnector

logger = get_logger(__name__)


class Connector(BaseConnector):
    nombre = "occ"
    BASE_URL = "https://www.occ.com.mx/empleos/"
    PRIORIDAD = 2  # Alta prioridad - conector estable

    def _parsear_fecha_texto(self, texto: str) -> Optional[datetime]:
        """Convierte texto de fecha relativa a datetime."""
        if not texto:
            return None
        texto_lower = texto.lower().strip()
        
        # Patrones comunes
        if any(x in texto_lower for x in ["hoy", "today", "reciente", "nueva"]):
            return datetime.now(UTC)
        if any(x in texto_lower for x in ["ayer", "yesterday"]):
            return datetime.now(UTC) - timedelta(days=1)
        
        # Hace X días/semanas
        match = re.search(r"hace\s+(\d+)\s*(día|dias|días|semana|semanas|hora|horas)", texto_lower)
        if match:
            cantidad = int(match.group(1))
            unidad = match.group(2)
            if "hora" in unidad:
                return datetime.now(UTC) - timedelta(hours=cantidad)
            elif "día" in unidad or "dia" in unidad:
                return datetime.now(UTC) - timedelta(days=cantidad)
            elif "semana" in unidad:
                return datetime.now(UTC) - timedelta(weeks=cantidad)
        
        # Patrón en inglés "X days ago"
        match = re.search(r"(\d+)\s*(day|days|week|weeks|hour|hours)\s*ago", texto_lower)
        if match:
            cantidad = int(match.group(1))
            unidad = match.group(2)
            if "hour" in unidad:
                return datetime.now(UTC) - timedelta(hours=cantidad)
            elif "day" in unidad:
                return datetime.now(UTC) - timedelta(days=cantidad)
            elif "week" in unidad:
                return datetime.now(UTC) - timedelta(weeks=cantidad)
        
        return None

    def buscar(self, config: Config) -> Iterable[JobOffer]:
        ofertas: List[JobOffer] = []
        # Usar palabras clave de configuración
        keyword = config.palabras_clave_incluir[0] if config.palabras_clave_incluir else "mantenimiento"
        page = 1
        while len(ofertas) < config.limite_por_fuente:
            params = {
                "q": keyword,
                "page": page,
            }
            try:
                respuesta = self._get(self.BASE_URL, params=params)
            except Exception as e:
                logger.warning(f"OCC página {page} falló: {e}")
                break
            soup = BeautifulSoup(respuesta.text, "lxml")
            # Guardar snapshot del HTML de la primera página para depuración de selectores
            if page == 1:
                try:
                    snapshot_dir = Path("logs") / "snapshots"
                    snapshot_dir.mkdir(parents=True, exist_ok=True)
                    (snapshot_dir / f"occ_page_{page}.html").write_text(respuesta.text, encoding="utf-8")
                except Exception as e:
                    logger.debug(f"No se pudo guardar snapshot OCC: {e}")
            # Nuevo DOM (2025-09): las tarjetas tienen atributo data-offers-grid-offer-item-container
            # y un id del tipo "jobcard-<OfferId>". Dentro, el título está en un <h2> y la empresa en
            # un contenedor con clase .line-clamp-title. La ubicación aparece en .no-alter-loc-text p.
            cards = soup.select('[data-offers-grid-offer-item-container]')
            if not cards:
                logger.debug(f"OCC: no hay más resultados en página {page}")
                break
            for card in cards:
                if len(ofertas) >= config.limite_por_fuente:
                    break
                # Identificador de oferta y URL
                offer_id = None
                card_id = card.get("id") or ""
                m = re.search(r"jobcard-(\d+)", card_id)
                if m:
                    offer_id = m.group(1)
                else:
                    # Fallback al atributo data-id
                    data_id = card.get("data-id")
                    if data_id and data_id.isdigit():
                        offer_id = data_id

                # Título
                titulo_el = card.select_one("h2")
                if not titulo_el or not self._limpiar_texto(titulo_el.text):
                    continue

                # Empresa
                empresa_el = card.select_one(".line-clamp-title")
                empresa_txt = self._limpiar_texto(empresa_el.text) if empresa_el else ""
                if not empresa_txt and "Empresa confidencial" in card.get_text(" "):
                    empresa_txt = "Empresa confidencial"

                # Ubicación
                ubicacion_el = card.select_one(".no-alter-loc-text p")

                # Salario
                salario_txt = ""
                # Primer <span> con símbolo de moneda dentro de la tarjeta
                for sp in card.find_all("span"):
                    t = self._limpiar_texto(sp.get_text())
                    if "$" in t or "MXN" in t:
                        salario_txt = t
                        break
                salario_min = salario_max = None
                moneda = None
                if salario_txt:
                    # Extraer números con miles (23,000) del texto
                    nums = [int(x.replace(",", "")) for x in re.findall(r"\$\s*([0-9.,]+)", salario_txt)]
                    if nums:
                        moneda = "MXN"
                        salario_min = nums[0]
                        if len(nums) > 1:
                            salario_max = nums[1]

                # Fecha de publicación - buscar en varios elementos
                fecha_publicacion = None
                fecha_selectors = [
                    "span[class*='date']", "span[class*='tiempo']", "span[class*='published']",
                    "div[class*='date']", "p[class*='date']", "small"
                ]
                for sel in fecha_selectors:
                    fecha_el = card.select_one(sel)
                    if fecha_el:
                        fecha_publicacion = self._parsear_fecha_texto(fecha_el.text)
                        if fecha_publicacion:
                            break
                
                # Si no encontramos fecha específica, buscar en texto general
                if not fecha_publicacion:
                    card_text = card.get_text(" ", strip=True)
                    fecha_publicacion = self._parsear_fecha_texto(card_text)
                
                # Ofertas visibles son generalmente recientes
                if not fecha_publicacion:
                    fecha_publicacion = datetime.now(UTC)

                # Construir URL de detalle basada en el id (ruta SEO sin slug también funciona)
                url_oferta = ""
                if offer_id:
                    url_oferta = f"https://www.occ.com.mx/empleo/oferta/{offer_id}"

                oferta = JobOffer(
                    titulo=self._limpiar_texto(titulo_el.text),
                    empresa=empresa_txt,
                    url=url_oferta or "",
                    fuente=self.nombre,
                    ubicacion=self._limpiar_texto(ubicacion_el.text if ubicacion_el else "México"),
                    modalidad=None,
                    tipo_contrato=None,
                    seniority=None,
                    salario_min=salario_min,
                    salario_max=salario_max,
                    moneda=moneda,
                    fecha_publicacion=fecha_publicacion,
                    descripcion_resumen=None,
                    raw={},
                )
                ofertas.append(oferta)
            # Avanzar a la siguiente página después de procesar la actual
            page += 1
        logger.info(f"OCC devolvió {len(ofertas)} ofertas")
        return ofertas
