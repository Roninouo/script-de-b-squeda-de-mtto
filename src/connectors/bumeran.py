"""Conector para Bumeran México usando Playwright.

Conector de prioridad media - requiere navegador headless.

Bumeran es una SPA (Single Page Application) con React que requiere
renderizado JavaScript para extraer las ofertas de trabajo.
"""
from __future__ import annotations

import re
from datetime import datetime, timedelta, UTC
from pathlib import Path
from typing import Iterable, List, Optional

from bs4 import BeautifulSoup

from ..core.models import JobOffer
from ..utils.config import Config
from ..utils.logger import get_logger
from .browser_base import BrowserConnector

logger = get_logger(__name__)


class Connector(BrowserConnector):
    """Conector de Bumeran usando Playwright para renderizar la SPA."""

    nombre = "bumeran"
    BASE_URL = "https://www.bumeran.com.mx/empleos-busqueda-{keyword}.html"
    PRIORIDAD = 4  # Prioridad media-baja - requiere browser
    # Selectores CSS actualizados para la SPA de Bumeran
    SELECTOR_CARDS = '[class*="CardAviso"], [class*="aviso"], [data-qa="aviso"]'
    SELECTOR_TITULO = 'h2 a, [class*="Title"] a, [data-qa="aviso-titulo"]'
    SELECTOR_EMPRESA = '[class*="Empresa"], [class*="company"], [data-qa="aviso-empresa"]'
    SELECTOR_UBICACION = '[class*="Ubicacion"], [class*="location"], [data-qa="aviso-ubicacion"]'
    SELECTOR_SALARIO = '[class*="Salario"], [class*="salary"], [data-qa="aviso-salario"]'
    SELECTOR_RESUMEN = '[class*="Resumen"], [class*="description"]'
    SELECTOR_FECHA = '[class*="Fecha"], [class*="date"], [class*="tiempo"], [data-qa="aviso-fecha"]'
    # Tiempo de espera para que cargue el contenido dinámico (ms)
    WAIT_TIMEOUT = 15000

    def _parsear_fecha_texto(self, texto: str) -> Optional[datetime]:
        """Convierte texto de fecha relativa a datetime."""
        if not texto:
            return None
        texto_lower = texto.lower().strip()
        
        if any(x in texto_lower for x in ["hoy", "today", "nueva", "reciente"]):
            return datetime.now(UTC)
        if any(x in texto_lower for x in ["ayer", "yesterday"]):
            return datetime.now(UTC) - timedelta(days=1)
        
        # Hace X días/horas
        match = re.search(r"hace\s+(\d+)\s*(día|dias|días|hora|horas|semana|semanas)", texto_lower)
        if match:
            cantidad = int(match.group(1))
            unidad = match.group(2)
            if "hora" in unidad:
                return datetime.now(UTC) - timedelta(hours=cantidad)
            elif "semana" in unidad:
                return datetime.now(UTC) - timedelta(weeks=cantidad)
            return datetime.now(UTC) - timedelta(days=cantidad)
        
        return None

    def buscar(self, config: Config) -> Iterable[JobOffer]:
        """Busca ofertas en Bumeran usando Playwright para renderizar la SPA."""
        ofertas: List[JobOffer] = []
        keyword = config.palabras_clave_incluir[0] if config.palabras_clave_incluir else "mantenimiento"
        # Formatear keyword para URL (espacios -> guiones)
        keyword_url = keyword.lower().replace(" ", "-")

        try:
            with self._get_page(headless=True) as page:
                url = self.BASE_URL.format(keyword=keyword_url)
                logger.info(f"Bumeran: navegando a {url}")

                page.goto(url, wait_until="domcontentloaded")

                # Esperar a que cargue el contenido dinámico
                content_loaded = self._wait_for_content(
                    page, self.SELECTOR_CARDS, timeout=self.WAIT_TIMEOUT
                )

                if not content_loaded:
                    logger.warning("Bumeran: no se detectaron cards de ofertas, intentando scroll")
                    # Intentar scroll para cargar contenido lazy
                    self._scroll_page(page, scroll_count=3, delay_ms=2000)

                # Guardar snapshot para debugging
                html_content = page.content()
                self._guardar_snapshot(html_content, page_num=1)

                # Parsear con BeautifulSoup
                soup = BeautifulSoup(html_content, "lxml")
                cards = soup.select(self.SELECTOR_CARDS)

                if not cards:
                    logger.warning(
                        f"Bumeran: no se encontraron ofertas con selectores actuales. "
                        f"Revisa logs/snapshots/bumeran_page_1.html"
                    )
                    return []

                logger.info(f"Bumeran: encontradas {len(cards)} cards de ofertas")

                for card in cards:
                    if len(ofertas) >= config.limite_por_fuente:
                        break

                    oferta = self._parsear_card(card)
                    if oferta:
                        ofertas.append(oferta)

        except ImportError:
            logger.error(
                "Playwright no instalado. Ejecuta:\n"
                "  pip install playwright\n"
                "  playwright install chromium"
            )
            return []
        except Exception as e:
            logger.error(f"Error en Bumeran: {e}")
            return []

        logger.info(f"Bumeran devolvió {len(ofertas)} ofertas")
        return ofertas

    def _parsear_card(self, card) -> JobOffer | None:
        """Extrae datos de una card de oferta."""
        # Buscar título y URL
        titulo_el = card.select_one(self.SELECTOR_TITULO)
        if not titulo_el:
            return None

        titulo = self._limpiar_texto(titulo_el.text)
        url = titulo_el.get("href") or ""
        if url and not url.startswith("http"):
            url = f"https://www.bumeran.com.mx{url}"

        # Empresa
        empresa_el = card.select_one(self.SELECTOR_EMPRESA)
        empresa = self._limpiar_texto(empresa_el.text if empresa_el else "")

        # Ubicación
        ubicacion_el = card.select_one(self.SELECTOR_UBICACION)
        ubicacion = self._limpiar_texto(ubicacion_el.text if ubicacion_el else "México")

        # Salario (intentar extraer)
        salario_min, salario_max, moneda = self._extraer_salario(card)

        # Resumen
        resumen_el = card.select_one(self.SELECTOR_RESUMEN)
        resumen = self._limpiar_texto(resumen_el.text if resumen_el else "")

        # Fecha de publicación
        fecha_publicacion = None
        fecha_el = card.select_one(self.SELECTOR_FECHA)
        if fecha_el:
            fecha_publicacion = self._parsear_fecha_texto(fecha_el.text)
        if not fecha_publicacion:
            # Buscar en texto general
            card_text = card.get_text(" ", strip=True)
            fecha_publicacion = self._parsear_fecha_texto(card_text)
        if not fecha_publicacion:
            fecha_publicacion = datetime.now(UTC)

        return JobOffer(
            titulo=titulo,
            empresa=empresa,
            url=url,
            fuente=self.nombre,
            ubicacion=ubicacion,
            modalidad=None,
            tipo_contrato=None,
            seniority=None,
            salario_min=salario_min,
            salario_max=salario_max,
            moneda=moneda,
            fecha_publicacion=fecha_publicacion,
            descripcion_resumen=resumen,
            raw={},
        )

    def _extraer_salario(self, card) -> tuple[float | None, float | None, str | None]:
        """Intenta extraer información de salario de la card."""
        salario_el = card.select_one(self.SELECTOR_SALARIO)
        if not salario_el:
            return None, None, None

        texto = self._limpiar_texto(salario_el.text)
        if not texto:
            return None, None, None

        # Intentar parsear rangos como "$15,000 - $20,000 MXN"
        numeros = re.findall(r"[\d,]+", texto)
        moneda = "MXN" if "mxn" in texto.lower() or "$" in texto else None

        try:
            if len(numeros) >= 2:
                salario_min = float(numeros[0].replace(",", ""))
                salario_max = float(numeros[1].replace(",", ""))
                return salario_min, salario_max, moneda
            elif len(numeros) == 1:
                salario = float(numeros[0].replace(",", ""))
                return salario, salario, moneda
        except (ValueError, IndexError):
            pass

        return None, None, None

    def _guardar_snapshot(self, html: str, page_num: int) -> None:
        """Guarda HTML para debugging de selectores."""
        try:
            snapshot_dir = Path("logs") / "snapshots"
            snapshot_dir.mkdir(parents=True, exist_ok=True)
            filepath = snapshot_dir / f"bumeran_page_{page_num}.html"
            filepath.write_text(html, encoding="utf-8")
            logger.debug(f"Snapshot guardado: {filepath}")
        except Exception as e:
            logger.warning(f"No se pudo guardar snapshot: {e}")
