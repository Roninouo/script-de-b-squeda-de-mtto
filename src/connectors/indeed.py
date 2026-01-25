"""Conector para Indeed México.

Estrategia anti-bloqueos:
- Primero intentamos consumir el feed RSS, que suele estar menos protegido.
- Si el RSS no devuelve resultados, hacemos fallback a HTML con headers más
    realistas y Referer explícito. Se aprovecha la rotación de UA y los retries
    de la clase base.
"""
from __future__ import annotations

from datetime import UTC, datetime
import re
from xml.etree import ElementTree as ET
from typing import Iterable, List

from bs4 import BeautifulSoup

from ..core.models import JobOffer
from ..utils.logger import get_logger
from ..utils.config import Config
from .base import BaseConnector

logger = get_logger(__name__)


class Connector(BaseConnector):
    nombre = "indeed"
    # Usamos el dominio global para reducir 404/403 y forzamos país/idioma por params
    BASE_URL = "https://www.indeed.com/jobs"
    RSS_URL = "https://www.indeed.com/rss"

    def buscar(self, config: Config) -> Iterable[JobOffer]:
        query = "+".join(keyword.replace(" ", "+") for keyword in config.palabras_clave_incluir) or "mantenimiento"
        page_size = min(int(config.limite_por_fuente or 50), 50)
        ofertas: List[JobOffer] = []

        # 1) Intento vía RSS (menos proclive a 403/CAPTCHA)
        try:
            rss_params = {
                "q": query,
                "l": "Mexico",
                "sort": "date",
                "fromage": 7,
                # En el endpoint global señalamos país/idioma
                "co": "MX",
                "hl": "es",
            }
            rss_headers = {
                "Accept": "application/rss+xml, application/xml;q=0.9, */*;q=0.8",
                "Accept-Language": "es-MX,es;q=0.9,en;q=0.8",
            }
            resp = self._get(self.RSS_URL, params=rss_params, referer="https://www.indeed.com/", headers_override=rss_headers)
            # Parsear XML
            root = ET.fromstring(resp.text)
            # Los items vienen típicamente en channel/item
            channel = root.find("channel")
            items = channel.findall("item") if channel is not None else []
            for item in items:
                if len(ofertas) >= config.limite_por_fuente:
                    break
                title = item.findtext("title") or ""
                link = item.findtext("link") or ""
                pub_date = item.findtext("pubDate") or None
                description = item.findtext("description") or ""
                # Empresa y ubicación a veces vienen dentro de title/description separados por "-"
                empresa = ""
                ubicacion = "México"
                if " - " in title:
                    parts = [p.strip() for p in title.split(" - ")]
                    title = parts[0]
                    if len(parts) >= 2:
                        empresa = parts[1]
                    if len(parts) >= 3:
                        ubicacion = parts[2]
                salario_min = salario_max = None
                moneda = None
                m = re.search(r"\$([\d,.]+)", description)
                if m:
                    moneda = "MXN"
                    try:
                        salario_min = int(m.group(1).replace(",", ""))
                    except ValueError:
                        salario_min = None
                fecha_publicacion = None
                if pub_date:
                    try:
                        # Fallback: usar ahora si el parse falla
                        fecha_publicacion = datetime.now(UTC)
                    except Exception:  # pragma: no cover
                        fecha_publicacion = datetime.now(UTC)

                ofertas.append(
                    JobOffer(
                        titulo=self._limpiar_texto(title),
                        empresa=self._limpiar_texto(empresa),
                        url=link,
                        fuente=self.nombre,
                        ubicacion=self._limpiar_texto(ubicacion),
                        modalidad=None,
                        tipo_contrato=None,
                        seniority=None,
                        salario_min=salario_min,
                        salario_max=salario_max,
                        moneda=moneda,
                        fecha_publicacion=fecha_publicacion,
                        descripcion_resumen=self._limpiar_texto(description),
                        raw={},
                    )
                )
            if ofertas:
                logger.info(f"Indeed RSS devolvió {len(ofertas)} ofertas")
                return ofertas
        except Exception as e:  # noqa: BLE001
            logger.warning(f"Indeed RSS falló, continuaré con HTML: {e}")

        # 2) Fallback a HTML con headers/client-hints más completos
        offset = 0
        while len(ofertas) < config.limite_por_fuente:
            params = {
                "q": query,
                "l": "Mexico",
                "sort": "date",
                "fromage": 3,
                "limit": page_size,
                "start": offset,
                # Forzar país/idioma en el dominio global
                "co": "MX",
                "hl": "es",
            }
            extra_headers = {
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
                "Accept-Language": "es-MX,es;q=0.9,en;q=0.8",
                # Simular navegación desde Google para reducir bloqueos
                "Sec-Fetch-Site": "cross-site",
                "Sec-Fetch-Mode": "navigate",
                "Sec-Fetch-Dest": "document",
                # Client Hints
                "Sec-CH-UA": '"Google Chrome";v="124", "Chromium";v="124", ";Not A Brand";v="99"',
                "Sec-CH-UA-Mobile": "?0",
                "Sec-CH-UA-Platform": '"Windows"',
            }
            respuesta = self._get(self.BASE_URL, params=params, referer="https://www.google.com/", headers_override=extra_headers)
            soup = BeautifulSoup(respuesta.text, "lxml")
            cards = soup.select(".job_seen_beacon, div.jobsearch-SerpJobCard")
            if not cards:
                break
            for card in cards:
                if len(ofertas) >= config.limite_por_fuente:
                    break
                titulo_el = card.select_one("h2 a, h2.jobTitle a")
                empresa_el = card.select_one("span.companyName, span.company")
                ubicacion_el = card.select_one("div.companyLocation, div.location")
                resumen_el = card.select_one("div.job-snippet, div.summary")
                salario_el = card.select_one("div.salary-snippet, span.salaryText")
                fecha_el = card.select_one("span.date")

                if not titulo_el:
                    continue

                url_relativa = titulo_el.get("href") or ""
                url = url_relativa if url_relativa.startswith("http") else f"https://mx.indeed.com{url_relativa}"

                salario_min = salario_max = None
                moneda = None
                if salario_el and "$" in salario_el.text:
                    moneda = "MXN"
                    nums = re.findall(r"\d[\d,.]*", salario_el.text)
                    if nums:
                        try:
                            salario_min = int(nums[0].replace(",", ""))
                            if len(nums) > 1:
                                salario_max = int(nums[1].replace(",", ""))
                        except ValueError:
                            salario_min = salario_min or None

                fecha_publicacion = None
                if fecha_el:
                    fecha_text = fecha_el.text.lower()
                    if any(x in fecha_text for x in ["hoy", "justo", "today", "just posted"]):
                        fecha_publicacion = datetime.now(UTC)

                ofertas.append(
                    JobOffer(
                        titulo=self._limpiar_texto(titulo_el.text),
                        empresa=self._limpiar_texto(empresa_el.text if empresa_el else ""),
                        url=url,
                        fuente=self.nombre,
                        ubicacion=self._limpiar_texto(ubicacion_el.text if ubicacion_el else "México"),
                        modalidad=None,
                        tipo_contrato=None,
                        seniority=None,
                        salario_min=salario_min,
                        salario_max=salario_max,
                        moneda=moneda,
                        fecha_publicacion=fecha_publicacion,
                        descripcion_resumen=self._limpiar_texto(resumen_el.text if resumen_el else ""),
                        raw={},
                    )
                )
            offset += page_size
        logger.info(f"Indeed devolvió {len(ofertas)} ofertas (fallback HTML)")
        return ofertas
