"""Conector para el portal de empleo del gobierno de México (empleo.gob.mx).

PRIORIDAD BAJA - Requiere navegador headless y puede ser lento.
"""
from __future__ import annotations

import re
import time
from datetime import datetime, timedelta, UTC
from typing import Iterable, Optional
from urllib.parse import urlencode

from bs4 import BeautifulSoup

from .browser_base import BrowserConnector
from ..core.models import JobOffer
from ..utils.config import Config
from ..utils.logger import get_logger

logger = get_logger(__name__)


class Connector(BrowserConnector):
    """Conector para el portal de empleo del gobierno de México."""

    nombre: str = "empleo_gob_mx"
    BASE_URL = "https://www.empleo.gob.mx/PortalDigital"
    PRIORIDAD = 6  # Prioridad baja - requiere browser y es lento
    
    def __init__(self) -> None:
        super().__init__()
        self._raw_html_pages: dict[int, str] = {}

    def buscar(self, config: Config) -> Iterable[JobOffer]:
        """Ejecuta la búsqueda de ofertas en empleo.gob.mx."""
        ofertas_encontradas: list[JobOffer] = []
        
        for keyword in config.palabras_clave_incluir[:3]:  # Limitar keywords
            try:
                ofertas = self._buscar_keyword(keyword, config)
                ofertas_encontradas.extend(ofertas)
                
                if len(ofertas_encontradas) >= config.limite_por_fuente:
                    break
                    
                # Pausa entre búsquedas para evitar bloqueos
                time.sleep(2)
                
            except Exception as e:
                logger.warning(f"Error buscando '{keyword}' en empleo.gob.mx: {e}")
                continue
        
        # Deduplicar por URL
        vistos = set()
        ofertas_unicas = []
        for oferta in ofertas_encontradas:
            if oferta.url not in vistos:
                vistos.add(oferta.url)
                ofertas_unicas.append(oferta)
        
        logger.info(f"empleo.gob.mx: {len(ofertas_unicas)} ofertas encontradas")
        return ofertas_unicas[:config.limite_por_fuente]

    def _buscar_keyword(self, keyword: str, config: Config) -> list[JobOffer]:
        """Busca ofertas para una palabra clave específica."""
        ofertas: list[JobOffer] = []
        
        with self._get_page(headless=True) as page:
            try:
                # Navegar a la página de búsqueda
                search_url = f"{self.BASE_URL}/buscadorOfertas"
                logger.debug(f"Navegando a {search_url}")
                page.goto(search_url, timeout=30000)
                
                # Esperar a que cargue el formulario de búsqueda
                page.wait_for_load_state("networkidle", timeout=15000)
                
                # Intentar encontrar el campo de búsqueda
                search_selectors = [
                    'input[name="palabraClave"]',
                    'input[id="palabraClave"]',
                    'input[type="text"][placeholder*="buscar"]',
                    'input.form-control[type="text"]',
                ]
                
                search_input = None
                for selector in search_selectors:
                    try:
                        search_input = page.locator(selector).first
                        if search_input.is_visible():
                            break
                    except Exception:
                        continue
                
                if search_input and search_input.is_visible():
                    # Llenar búsqueda
                    search_input.fill(keyword)
                    time.sleep(0.5)
                    
                    # Buscar botón de submit
                    submit_selectors = [
                        'button[type="submit"]',
                        'input[type="submit"]',
                        'button:has-text("Buscar")',
                        '.btn-primary',
                    ]
                    
                    for selector in submit_selectors:
                        try:
                            btn = page.locator(selector).first
                            if btn.is_visible():
                                btn.click()
                                break
                        except Exception:
                            continue
                    
                    # Esperar resultados
                    page.wait_for_load_state("networkidle", timeout=20000)
                    time.sleep(2)
                
                # Guardar HTML raw
                html_content = page.content()
                self._raw_html_pages[1] = html_content
                
                # Parsear resultados
                soup = BeautifulSoup(html_content, "lxml")
                ofertas = self._parsear_resultados(soup, html_content, config)
                
            except Exception as e:
                logger.error(f"Error en búsqueda empleo.gob.mx: {e}")
        
        return ofertas

    def _parsear_resultados(
        self, 
        soup: BeautifulSoup, 
        html_content: str,
        config: Config
    ) -> list[JobOffer]:
        """Parsea los resultados de búsqueda."""
        ofertas: list[JobOffer] = []
        
        # Selectores posibles para las tarjetas de ofertas
        card_selectors = [
            ".card.oferta",
            ".oferta-card",
            ".resultado-oferta",
            ".list-group-item",
            "article.oferta",
            ".vacancy-item",
            "div[class*='oferta']",
            "div[class*='vacancy']",
        ]
        
        cards = []
        for selector in card_selectors:
            cards = soup.select(selector)
            if cards:
                logger.debug(f"Encontradas {len(cards)} ofertas con selector: {selector}")
                break
        
        if not cards:
            # Intentar buscar por estructura genérica
            cards = soup.find_all("div", class_=re.compile(r"card|item|result", re.I))
            logger.debug(f"Búsqueda genérica: {len(cards)} elementos")
        
        for card in cards[:config.limite_por_fuente]:
            try:
                oferta = self._parsear_oferta(card, html_content)
                if oferta:
                    ofertas.append(oferta)
            except Exception as e:
                logger.debug(f"Error parseando oferta: {e}")
                continue
        
        return ofertas

    def _parsear_oferta(
        self, 
        card: BeautifulSoup, 
        html_content: str
    ) -> Optional[JobOffer]:
        """Parsea una tarjeta de oferta individual."""
        # Buscar título
        titulo_elem = (
            card.select_one("h3, h4, h5, .titulo, .title, a[href*='oferta']") or
            card.find("a")
        )
        if not titulo_elem:
            return None
        
        titulo = titulo_elem.get_text(strip=True)
        if not titulo or len(titulo) < 5:
            return None
        
        # Buscar URL
        url = ""
        link = card.find("a", href=True)
        if link:
            href = link.get("href", "")
            if href.startswith("/"):
                url = f"https://www.empleo.gob.mx{href}"
            elif href.startswith("http"):
                url = href
            else:
                url = f"https://www.empleo.gob.mx/{href}"
        
        if not url:
            return None
        
        # Buscar empresa
        empresa_elem = card.select_one(".empresa, .company, [class*='empresa']")
        empresa = empresa_elem.get_text(strip=True) if empresa_elem else "Gobierno de México"
        
        # Buscar ubicación
        ubicacion_elem = card.select_one(".ubicacion, .location, [class*='ubicacion'], [class*='lugar']")
        ubicacion = ubicacion_elem.get_text(strip=True) if ubicacion_elem else "México"
        
        # Buscar salario
        salario_min, salario_max = self._extraer_salario(card)
        
        # Buscar descripción
        desc_elem = card.select_one(".descripcion, .description, p")
        descripcion = desc_elem.get_text(strip=True)[:500] if desc_elem else None
        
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
            moneda="MXN",
            fecha_publicacion=None,
            descripcion_resumen=descripcion,
            raw={"html": str(card)},
            scraped_at=datetime.now(UTC),
        )

    def _extraer_salario(self, card: BeautifulSoup) -> tuple[Optional[float], Optional[float]]:
        """Extrae el rango salarial de una tarjeta."""
        salario_text = ""
        
        salario_elem = card.select_one(".salario, .salary, [class*='salario'], [class*='sueldo']")
        if salario_elem:
            salario_text = salario_elem.get_text(strip=True)
        else:
            # Buscar en todo el texto
            text = card.get_text()
            match = re.search(r'\$[\d,]+(?:\s*-\s*\$[\d,]+)?', text)
            if match:
                salario_text = match.group()
        
        if not salario_text:
            return None, None
        
        # Extraer números
        numeros = re.findall(r'[\d,]+', salario_text.replace(',', ''))
        numeros = [int(n) for n in numeros if n.isdigit() and int(n) > 1000]
        
        if len(numeros) >= 2:
            return float(min(numeros)), float(max(numeros))
        elif len(numeros) == 1:
            return float(numeros[0]), None
        
        return None, None
