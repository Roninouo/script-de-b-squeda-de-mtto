"""Conector para Computrabajo México."""
from __future__ import annotations

from datetime import datetime
from typing import Iterable, List

from bs4 import BeautifulSoup

from ..core.models import JobOffer
from ..utils.config import Config
from ..utils.logger import get_logger
from .base import BaseConnector

logger = get_logger(__name__)


class Connector(BaseConnector):
    nombre = "computrabajo"
    # Usar dominio que normalmente usa los redirects
    BASE_URL = "https://mx.computrabajo.com/trabajo-de-{}"

    def buscar(self, config: Config) -> Iterable[JobOffer]:
        keyword = config.palabras_clave_incluir[0] if config.palabras_clave_incluir else "mantenimiento"
        slug = keyword.lower().replace(" ", "-")
        url = self.BASE_URL.format(slug)
        ofertas: List[JobOffer] = []
        page = 1
        while len(ofertas) < config.limite_por_fuente:
            url_p = f"{url}?p={page}"
            respuesta = self._get(url_p, referer=url)
            soup = BeautifulSoup(respuesta.text, "lxml")
            cards = soup.select("article.box_offer, article.box_offer.js_offer")
            if not cards:
                break
            for card in cards:
                if len(ofertas) >= config.limite_por_fuente:
                    break
                titulo_el = card.select_one("a.js-o-link")
                empresa_el = card.select_one("p.fs16.fc_base.mt5")
                ubicacion_el = card.select_one("p.fs13.fc_aux.mt5")
                resumen_el = card.select_one("p.fs13.fc_aux.mt10")
                salario_el = card.select_one("p.fs18.fc_base")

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
                    fecha_publicacion=None,
                    descripcion_resumen=self._limpiar_texto(resumen_el.text if resumen_el else ""),
                    raw={},
                )
                ofertas.append(oferta)
            page += 1
        logger.info(f"Computrabajo devolvió {len(ofertas)} ofertas")
        return ofertas
