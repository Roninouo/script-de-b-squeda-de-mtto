"""Clase base para conectores que requieren renderizado JavaScript (SPAs).

Utiliza Playwright para manejar sitios que cargan contenido dinámicamente.
"""
from __future__ import annotations

import random
from contextlib import contextmanager
from typing import Generator, Iterable, Optional

from ..core.models import JobOffer
from ..utils.logger import get_logger

logger = get_logger(__name__)

__all__ = ["BrowserConnector"]

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:125.0) Gecko/20100101 Firefox/125.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 13_4) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.4 Safari/605.1.15",
]


class BrowserConnector:
    """Conector base para sitios que requieren JavaScript/navegador."""

    nombre: str = "browser_base"
    _playwright: Optional[object] = None
    _browser: Optional[object] = None

    def __init__(self) -> None:
        self._playwright = None
        self._browser = None

    @contextmanager
    def _get_page(self, headless: bool = True) -> Generator:
        """Context manager que proporciona una página de Playwright.

        Uso:
            with self._get_page() as page:
                page.goto(url)
                content = page.content()
        """
        try:
            from playwright.sync_api import sync_playwright
        except ImportError as e:
            logger.error(
                "Playwright no está instalado. Ejecuta: pip install playwright && playwright install chromium"
            )
            raise ImportError(
                "Playwright requerido para este conector. "
                "Instala con: pip install playwright && playwright install chromium"
            ) from e

        playwright = sync_playwright().start()
        try:
            browser = playwright.chromium.launch(
                headless=headless,
                args=[
                    "--disable-blink-features=AutomationControlled",
                    "--no-sandbox",
                    "--disable-dev-shm-usage",
                ],
            )
            context = browser.new_context(
                user_agent=random.choice(USER_AGENTS),
                viewport={"width": 1920, "height": 1080},
                locale="es-MX",
                timezone_id="America/Mexico_City",
            )
            # Ocultar webdriver para evitar detección
            context.add_init_script("""
                Object.defineProperty(navigator, 'webdriver', {
                    get: () => undefined
                });
            """)
            page = context.new_page()
            try:
                yield page
            finally:
                page.close()
                context.close()
                browser.close()
        finally:
            playwright.stop()

    def _wait_for_content(
        self,
        page,
        selector: str,
        timeout: int = 30000,
        state: str = "visible",
    ) -> bool:
        """Espera a que un selector esté presente en la página.

        Args:
            page: Página de Playwright
            selector: Selector CSS a esperar
            timeout: Tiempo máximo de espera en ms
            state: Estado a esperar ('attached', 'detached', 'visible', 'hidden')

        Returns:
            True si el elemento fue encontrado, False si timeout
        """
        try:
            page.wait_for_selector(selector, timeout=timeout, state=state)
            return True
        except Exception as e:
            logger.warning(f"Timeout esperando selector '{selector}': {e}")
            return False

    def _scroll_page(self, page, scroll_count: int = 3, delay_ms: int = 1000) -> None:
        """Realiza scroll gradual para cargar contenido lazy-loaded.

        Args:
            page: Página de Playwright
            scroll_count: Número de scrolls a realizar
            delay_ms: Delay entre scrolls en milisegundos
        """
        for i in range(scroll_count):
            page.evaluate("window.scrollBy(0, window.innerHeight)")
            page.wait_for_timeout(delay_ms)
            logger.debug(f"Scroll {i + 1}/{scroll_count}")

    def buscar(self, config) -> Iterable[JobOffer]:  # noqa: ANN001
        """Método abstracto - implementar en subclases."""
        raise NotImplementedError("Subclases deben implementar buscar()")

    @staticmethod
    def _limpiar_texto(texto: str | None) -> str:
        """Limpia y normaliza texto extraído."""
        if not texto:
            return ""
        return " ".join(texto.strip().split())
