"""Cliente para interactuar con Gemini Pro 2.5."""
from __future__ import annotations

import os
from typing import Any, Dict, List

import google.generativeai as genai

from .logger import get_logger

logger = get_logger(__name__)


class GeminiClient:
    def __init__(self) -> None:
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise EnvironmentError(
                "Se requiere la variable de entorno GEMINI_API_KEY para usar el conector de Gemini"
            )
        genai.configure(api_key=api_key)
        model_name = os.getenv("GEMINI_MODEL", "gemini-2.5-pro")
        self.model = genai.GenerativeModel(model_name)

    def buscar_ofertas(self, consulta: str, limite: int = 10) -> List[Dict[str, Any]]:
        prompt = (
            "Eres un asistente experto en búsqueda de empleo. Encuentra ofertas vigentes en portales "
            "mexicanos (LinkedIn, Indeed, OCC, Computrabajo, Bumeran, Jobrapido, etc.) relacionadas con "
            f"{consulta}. Devuelve SOLO JSON con una lista llamada 'results'. Cada elemento debe tener 'titulo', "
            "'empresa', 'url', 'fuente', 'ubicacion', 'salario', 'fecha_publicacion'."
        )
        response = self.model.generate_content(prompt)
        try:
            texto = response.text
            if not texto and getattr(response, "candidates", None):
                texto = "\n".join(
                    part.text for cand in response.candidates for part in cand.content.parts if part.text
                )
        except AttributeError as exc:  # noqa: BLE001
            logger.error(f"No se pudo interpretar la respuesta de Gemini: {exc}")
            return []
        try:
            import json

            contenido = json.loads(texto)
        except Exception as exc:  # noqa: BLE001
            logger.error(f"Error al parsear JSON de Gemini: {exc}")
            return []
        resultados = contenido.get("results", [])[:limite]
        return resultados
