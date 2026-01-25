"""Filtros para ofertas de trabajo."""
from __future__ import annotations

import unicodedata
from typing import Iterable, List
from urllib.parse import urlparse

from rapidfuzz import fuzz

from .models import JobOffer
from ..utils.config import Config


class JobFilter:
    def __init__(self, config: Config) -> None:
        self.config = config
        self._palabras_incluir = [self._normalizar_texto(p) for p in config.palabras_clave_incluir]
        self._palabras_excluir = [self._normalizar_texto(p) for p in config.palabras_clave_excluir]
        self._ubicaciones = [self._normalizar_texto(u) for u in config.ubicaciones]

    def filtrar(self, ofertas: Iterable[JobOffer]) -> List[JobOffer]:
        resultados: List[JobOffer] = []
        for oferta in ofertas:
            if not self._cumple_url_valida(oferta):
                continue
            if not self._cumple_palabras_clave(oferta):
                continue
            if not self._cumple_ubicacion(oferta):
                continue
            if not self._cumple_salario(oferta):
                continue
            resultados.append(oferta)
        return resultados

    @staticmethod
    def _normalizar_texto(texto: str) -> str:
        texto_lower = texto.lower()
        return unicodedata.normalize("NFKD", texto_lower).encode("ascii", "ignore").decode("ascii")

    def _texto_oferta(self, oferta: JobOffer) -> str:
        descripcion = oferta.descripcion_resumen or ""
        return self._normalizar_texto(f"{oferta.titulo} {descripcion}")

    def _cumple_palabras_clave(self, oferta: JobOffer) -> bool:
        texto = self._texto_oferta(oferta)
        if self._palabras_incluir:
            if not any(
                palabra in texto or fuzz.partial_ratio(palabra, texto) > 80
                for palabra in self._palabras_incluir
            ):
                return False
        if self._palabras_excluir:
            if any(palabra in texto for palabra in self._palabras_excluir):
                return False
        return True

    def _cumple_ubicacion(self, oferta: JobOffer) -> bool:
        if not self._ubicaciones:
            return True
        ubicacion = self._normalizar_texto(oferta.ubicacion or "")
        return any(loc in ubicacion for loc in self._ubicaciones)

    def _cumple_salario(self, oferta: JobOffer) -> bool:
        if not self.config.salario_minimo:
            return True
        salario_min = oferta.salario_min or oferta.salario_max
        if salario_min is None:
            return True
        return salario_min >= self.config.salario_minimo

    @staticmethod
    def _cumple_url_valida(oferta: JobOffer) -> bool:
        """Descarta ofertas con URLs vacías o malformadas.

        Args:
            oferta: Oferta a validar

        Returns:
            True si la URL es válida (http/https con dominio), False en caso contrario
        """
        url = oferta.url
        if not url or not url.strip():
            return False
        try:
            resultado = urlparse(url)
            # Validar que tenga esquema http/https y un dominio
            return resultado.scheme in ("http", "https") and bool(resultado.netloc)
        except Exception:
            return False
