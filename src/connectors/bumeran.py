"""Conector para Bumeran México.

NOTA: Bumeran usa una SPA (Single Page Application) con React que carga
contenido dinámicamente. El scraping tradicional con requests/BeautifulSoup
NO funciona correctamente. Este conector está deshabilitado temporalmente.

Para habilitar scraping de Bumeran se requeriría:
1. Selenium/Playwright para renderizar JavaScript
2. O encontrar una API interna que retorne JSON
"""
from __future__ import annotations

from typing import Iterable, List
from pathlib import Path

from bs4 import BeautifulSoup

from ..core.models import JobOffer
from ..utils.config import Config
from ..utils.logger import get_logger
from .base import BaseConnector

logger = get_logger(__name__)


class Connector(BaseConnector):
    nombre = "bumeran"
    BASE_URL = "https://www.bumeran.com.mx/empleos-busqueda.html"
    # Flag para deshabilitar este conector (SPA no scrapeable con requests)
    DISABLED = True

    def buscar(self, config: Config) -> Iterable[JobOffer]:
        if self.DISABLED:
            logger.warning(
                "Conector Bumeran deshabilitado: el sitio usa SPA/React que requiere "
                "renderizado JavaScript. Considera usar Selenium o remover de plataformas_activas."
            )
            return []

        ofertas: List[JobOffer] = []
        keyword = config.palabras_clave_incluir[0] if config.palabras_clave_incluir else "mantenimiento"
        page = 1
        while len(ofertas) < config.limite_por_fuente:
            params = {
                "q": keyword,
                "pais": "mx",
                "page": page,
            }
            respuesta = self._get(self.BASE_URL, params=params)
            soup = BeautifulSoup(respuesta.text, "lxml")
            # Snapshot HTML de la primera página para depurar selectores
            if page == 1:
                try:
                    snapshot_dir = Path("logs") / "snapshots"
                    snapshot_dir.mkdir(parents=True, exist_ok=True)
                    (snapshot_dir / f"bumeran_page_{page}.html").write_text(respuesta.text, encoding="utf-8")
                except Exception:
                    pass
            cards = soup.select("li.aviso")
            if not cards:
                break
            for card in cards:
                if len(ofertas) >= config.limite_por_fuente:
                    break
                titulo_el = card.select_one("h2 a")
                empresa_el = card.select_one("span.navisonav-empresa")
                ubicacion_el = card.select_one("span.navisonav-ubicacion")
                resumen_el = card.select_one("p.resumen")

                if not titulo_el:
                    continue

                url = titulo_el.get("href") or ""
                if url and not url.startswith("http"):
                    url = f"https://www.bumeran.com.mx{url}"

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
                    fecha_publicacion=None,
                    descripcion_resumen=self._limpiar_texto(resumen_el.text if resumen_el else ""),
                    raw={},
                )
                ofertas.append(oferta)
            # siguiente página
            page += 1
        logger.info(f"Bumeran devolvió {len(ofertas)} ofertas")
        return ofertas
