"""Conector para Glassdoor (scraping anónimo).

NOTA: Glassdoor tiene protecciones agresivas contra scraping.
Este conector tiene baja prioridad y puede fallar frecuentemente.
"""
from __future__ import annotations

import re
import time
from datetime import datetime, UTC
from typing import Iterable, Optional
from urllib.parse import quote_plus

from bs4 import BeautifulSoup

from .browser_base import BrowserConnector
from ..core.models import JobOffer
from ..utils.config import Config
from ..utils.logger import get_logger

logger = get_logger(__name__)


class Connector(BrowserConnector):
    """Conector para Glassdoor (scraping anónimo, baja prioridad)."""

    nombre: str = "glassdoor"
    BASE_URL = "https://www.glassdoor.com.mx"
    
    def __init__(self) -> None:
        super().__init__()
        self._raw_html_pages: dict[int, str] = {}

    def buscar(self, config: Config) -> Iterable[JobOffer]:
        """Ejecuta la búsqueda de ofertas en Glassdoor."""
        ofertas_encontradas: list[JobOffer] = []
        
        # Solo usar el primer keyword para minimizar requests
        keyword = config.palabras_clave_incluir[0] if config.palabras_clave_incluir else "mantenimiento"
        
        try:
            ofertas = self._buscar_keyword(keyword, config)
            ofertas_encontradas.extend(ofertas)
        except Exception as e:
            logger.warning(f"Error en Glassdoor (esperado - protección anti-bot): {e}")
        
        logger.info(f"glassdoor: {len(ofertas_encontradas)} ofertas encontradas")
        return ofertas_encontradas[:config.limite_por_fuente]

    def _buscar_keyword(self, keyword: str, config: Config) -> list[JobOffer]:
        """Busca ofertas para una palabra clave."""
        ofertas: list[JobOffer] = []
        
        with self._get_page(headless=True) as page:
            try:
                # Construir URL de búsqueda
                encoded_keyword = quote_plus(keyword)
                search_url = f"{self.BASE_URL}/Empleo/{encoded_keyword}-empleo-SRCH_KO0,{len(keyword)}.htm"
                
                logger.debug(f"Glassdoor: Navegando a búsqueda de '{keyword}'")
                
                # Configurar página para evitar detección
                page.set_extra_http_headers({
                    "Accept-Language": "es-MX,es;q=0.9,en;q=0.8",
                    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
                })
                
                # Navegar con timeout extendido
                page.goto(search_url, timeout=45000, wait_until="domcontentloaded")
                
                # Espera adicional para JavaScript
                time.sleep(3)
                
                # Verificar si hay CAPTCHA o bloqueo
                html_content = page.content()
                if self._detectar_bloqueo(html_content):
                    logger.warning("Glassdoor: Detectado CAPTCHA o bloqueo")
                    return []
                
                # Scroll para cargar más contenido
                page.evaluate("window.scrollTo(0, document.body.scrollHeight / 2)")
                time.sleep(1)
                
                # Guardar HTML raw
                html_content = page.content()
                self._raw_html_pages[1] = html_content
                
                # Parsear resultados
                soup = BeautifulSoup(html_content, "lxml")
                ofertas = self._parsear_resultados(soup, html_content, config)
                
            except Exception as e:
                logger.error(f"Error en búsqueda Glassdoor: {e}")
        
        return ofertas

    def _detectar_bloqueo(self, html: str) -> bool:
        """Detecta si Glassdoor ha bloqueado el acceso."""
        indicadores_bloqueo = [
            "captcha",
            "challenge",
            "access denied",
            "blocked",
            "unusual traffic",
            "verificación",
            "robot",
        ]
        html_lower = html.lower()
        return any(ind in html_lower for ind in indicadores_bloqueo)

    def _parsear_resultados(
        self, 
        soup: BeautifulSoup, 
        html_content: str,
        config: Config
    ) -> list[JobOffer]:
        """Parsea los resultados de búsqueda."""
        ofertas: list[JobOffer] = []
        
        # Selectores para tarjetas de empleo en Glassdoor
        card_selectors = [
            '[data-test="jobListing"]',
            '.react-job-listing',
            '.jobCard',
            'li[data-id]',
            '.job-listing',
            'article[data-job-id]',
            '.JobCard_jobCard',
        ]
        
        cards = []
        for selector in card_selectors:
            cards = soup.select(selector)
            if cards:
                logger.debug(f"Glassdoor: {len(cards)} ofertas con selector: {selector}")
                break
        
        if not cards:
            # Búsqueda por atributos comunes
            cards = soup.find_all(attrs={"data-job-id": True})
            if cards:
                logger.debug(f"Glassdoor: {len(cards)} ofertas por data-job-id")
        
        for card in cards[:config.limite_por_fuente]:
            try:
                oferta = self._parsear_oferta(card, html_content)
                if oferta:
                    ofertas.append(oferta)
            except Exception as e:
                logger.debug(f"Error parseando oferta Glassdoor: {e}")
                continue
        
        return ofertas

    def _parsear_oferta(
        self, 
        card: BeautifulSoup, 
        html_content: str
    ) -> Optional[JobOffer]:
        """Parsea una tarjeta de oferta individual."""
        # Buscar título
        titulo_selectors = [
            '[data-test="job-title"]',
            '.job-title',
            '.jobTitle',
            'a[data-test="job-link"]',
            'h2 a',
            'h3 a',
        ]
        
        titulo_elem = None
        for selector in titulo_selectors:
            titulo_elem = card.select_one(selector)
            if titulo_elem:
                break
        
        if not titulo_elem:
            titulo_elem = card.find("a")
        
        if not titulo_elem:
            return None
        
        titulo = titulo_elem.get_text(strip=True)
        if not titulo or len(titulo) < 3:
            return None
        
        # Buscar URL
        url = ""
        link = titulo_elem if titulo_elem.name == "a" else card.find("a", href=True)
        if link and link.get("href"):
            href = link.get("href", "")
            if href.startswith("/"):
                url = f"{self.BASE_URL}{href}"
            elif href.startswith("http"):
                url = href
        
        if not url:
            return None
        
        # Buscar empresa
        empresa_selectors = [
            '[data-test="employer-name"]',
            '.employer-name',
            '.employerName',
            '.company-name',
        ]
        
        empresa = "Empresa en Glassdoor"
        for selector in empresa_selectors:
            empresa_elem = card.select_one(selector)
            if empresa_elem:
                empresa = empresa_elem.get_text(strip=True)
                break
        
        # Buscar ubicación
        ubicacion_selectors = [
            '[data-test="job-location"]',
            '.location',
            '.job-location',
        ]
        
        ubicacion = "México"
        for selector in ubicacion_selectors:
            ubicacion_elem = card.select_one(selector)
            if ubicacion_elem:
                ubicacion = ubicacion_elem.get_text(strip=True)
                break
        
        # Buscar salario
        salario_min, salario_max = self._extraer_salario(card)
        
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
            descripcion_resumen=None,
            raw={"html": str(card)},
            scraped_at=datetime.now(UTC),
        )

    def _extraer_salario(self, card: BeautifulSoup) -> tuple[Optional[float], Optional[float]]:
        """Extrae el rango salarial."""
        salario_selectors = [
            '[data-test="salary-estimate"]',
            '.salary-estimate',
            '.salary',
            '.salaryEstimate',
        ]
        
        salario_text = ""
        for selector in salario_selectors:
            salario_elem = card.select_one(selector)
            if salario_elem:
                salario_text = salario_elem.get_text(strip=True)
                break
        
        if not salario_text:
            return None, None
        
        # Extraer números (formato puede ser "$15K - $20K" o similar)
        numeros = []
        
        # Buscar formato con K (miles)
        k_matches = re.findall(r'\$?([\d.]+)\s*K', salario_text, re.I)
        for match in k_matches:
            try:
                numeros.append(float(match) * 1000)
            except ValueError:
                pass
        
        # Buscar números directos
        if not numeros:
            num_matches = re.findall(r'[\d,]+', salario_text.replace(',', ''))
            for match in num_matches:
                try:
                    val = int(match)
                    if val > 1000:
                        numeros.append(float(val))
                except ValueError:
                    pass
        
        if len(numeros) >= 2:
            return min(numeros), max(numeros)
        elif len(numeros) == 1:
            return numeros[0], None
        
        return None, None
