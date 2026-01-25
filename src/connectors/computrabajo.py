"""Conector para Computrabajo México.

Conector estable y prioritario - bajo riesgo de bloqueo.
"""
from __future__ import annotations

import re
from datetime import datetime, timedelta, UTC
from typing import Iterable, List, Optional

from bs4 import BeautifulSoup

from ..core.models import JobOffer
from ..utils.config import Config
from ..utils.logger import get_logger
from .base import BaseConnector

logger = get_logger(__name__)

# Mapeo de textos relativos a días
TIEMPO_RELATIVO = {
    "hoy": 0,
    "ayer": 1,
    "hace 1 día": 1,
    "hace 2 días": 2,
    "hace 3 días": 3,
    "hace 4 días": 4,
    "hace 5 días": 5,
    "hace 6 días": 6,
    "hace 7 días": 7,
    "hace 1 semana": 7,
    "hace 2 semanas": 14,
    "hace 3 semanas": 21,
    "hace 1 mes": 30,
}


class Connector(BaseConnector):
    nombre = "computrabajo"
    # Usar dominio que normalmente usa los redirects
    BASE_URL = "https://mx.computrabajo.com/trabajo-de-{}"
    PRIORIDAD = 1  # Alta prioridad - conector estable

    def _parsear_fecha_relativa(self, texto: str) -> Optional[datetime]:
        """Convierte texto relativo de fecha a datetime."""
        if not texto:
            return None
        texto_lower = texto.lower().strip()
        
        # Buscar coincidencia directa
        for patron, dias in TIEMPO_RELATIVO.items():
            if patron in texto_lower:
                return datetime.now(UTC) - timedelta(days=dias)
        
        # Buscar patrón "hace X días/semanas"
        match = re.search(r"hace\s+(\d+)\s*(día|dias|semana|semanas|mes|meses)", texto_lower)
        if match:
            cantidad = int(match.group(1))
            unidad = match.group(2)
            if "día" in unidad or "dias" in unidad:
                return datetime.now(UTC) - timedelta(days=cantidad)
            elif "semana" in unidad:
                return datetime.now(UTC) - timedelta(weeks=cantidad)
            elif "mes" in unidad:
                return datetime.now(UTC) - timedelta(days=cantidad * 30)
        
        return None

    def buscar(self, config: Config) -> Iterable[JobOffer]:
        keyword = config.palabras_clave_incluir[0] if config.palabras_clave_incluir else "mantenimiento"
        slug = keyword.lower().replace(" ", "-")
        url = self.BASE_URL.format(slug)
        ofertas: List[JobOffer] = []
        page = 1
        while len(ofertas) < config.limite_por_fuente:
            url_p = f"{url}?p={page}"
            try:
                respuesta = self._get(url_p, referer=url)
            except Exception as e:
                logger.warning(f"Computrabajo página {page} falló: {e}")
                break
            soup = BeautifulSoup(respuesta.text, "lxml")
            cards = soup.select("article.box_offer, article.box_offer.js_offer")
            if not cards:
                logger.debug(f"Computrabajo: no hay más resultados en página {page}")
                break
            for card in cards:
                if len(ofertas) >= config.limite_por_fuente:
                    break
                titulo_el = card.select_one("a.js-o-link")
                empresa_el = card.select_one("p.fs16.fc_base.mt5")
                ubicacion_el = card.select_one("p.fs13.fc_aux.mt5")
                resumen_el = card.select_one("p.fs13.fc_aux.mt10")
                salario_el = card.select_one("p.fs18.fc_base")
                # Buscar fecha de publicación - puede estar en varios lugares
                fecha_el = card.select_one("span.fs13.fc_aux, p.fs12.fc_aux, span.date")

                if not titulo_el:
                    continue

                url_relativa = titulo_el.get("href") or ""
                url_oferta = f"https://www.computrabajo.com.mx{url_relativa}"

                salario_min = salario_max = None
                moneda = None
                if salario_el and "$" in salario_el.text:
                    moneda = "MXN"
                    numeros = [
                        int(part.replace(",", ""))
                        for part in salario_el.text.split()
                        if part.replace(",", "").isdigit()
                    ]
                    if numeros:
                        salario_min = numeros[0]
                        if len(numeros) > 1:
                            salario_max = numeros[1]

                # Extraer fecha de publicación
                fecha_publicacion = None
                if fecha_el:
                    fecha_publicacion = self._parsear_fecha_relativa(fecha_el.text)
                # Si no encontramos fecha, buscar en todo el texto de la card
                if not fecha_publicacion:
                    card_text = card.get_text(" ", strip=True).lower()
                    fecha_publicacion = self._parsear_fecha_relativa(card_text)
                # Fallback: usar fecha actual si es una oferta visible (probablemente reciente)
                if not fecha_publicacion:
                    fecha_publicacion = datetime.now(UTC)

                oferta = JobOffer(
                    titulo=self._limpiar_texto(titulo_el.text),
                    empresa=self._limpiar_texto(empresa_el.text if empresa_el else ""),
                    url=url_oferta,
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
                ofertas.append(oferta)
            page += 1
        logger.info(f"Computrabajo devolvió {len(ofertas)} ofertas")
        return ofertas
