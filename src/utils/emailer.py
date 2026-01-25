"""Servicio de envío de correo electrónico."""
from __future__ import annotations

import os
import smtplib
import time
from dataclasses import dataclass
from email.message import EmailMessage
from pathlib import Path
from typing import Iterable

from jinja2 import Environment, FileSystemLoader, select_autoescape

from ..core.models import JobOffer
from .logger import get_logger

logger = get_logger(__name__)

# Configuración de reintentos
MAX_REINTENTOS_SMTP = 3
RETARDO_BASE_SEGUNDOS = 1.0


def _formatear_salario(oferta: JobOffer) -> str:
    """Formatea el salario de una oferta para mostrar en el correo."""
    if not oferta.salario_min:
        return ""
    moneda = oferta.moneda or "MXN"
    if oferta.salario_max and oferta.salario_max != oferta.salario_min:
        return f"${oferta.salario_min:,} - ${oferta.salario_max:,} {moneda}"
    return f"${oferta.salario_min:,} {moneda}"


@dataclass
class EmailContext:
    fecha_actual: str
    enlaces: list[dict[str, str]]
    mensaje_sin_resultados: str


def _render_template(nombre: str, context: EmailContext) -> str:
    templates_dir = Path("config/templates")
    env = Environment(
        loader=FileSystemLoader(templates_dir),
        autoescape=select_autoescape(["html", "xml"]),
    )
    template = env.get_template(nombre)
    return template.render(
        fecha_actual=context.fecha_actual,
        enlaces=context.enlaces,
        mensaje_sin_resultados=context.mensaje_sin_resultados,
    )


def enviar_correo(
    ofertas: Iterable[JobOffer],
    plantilla: str,
    fecha_actual: str,
    destinatario: str,
) -> None:
    username = os.getenv("GMAIL_USERNAME")
    password = os.getenv("GMAIL_APP_PASSWORD")
    if not username or not password:
        logger.warning("No se configuró GMAIL_USERNAME o GMAIL_APP_PASSWORD. Se omite envío.")
        return

    enlaces = [
        {
            "url": oferta.url,
            "titulo": oferta.titulo,
            "fuente": oferta.fuente,
            "empresa": oferta.empresa or "",
            "ubicacion": oferta.ubicacion or "",
            "salario": _formatear_salario(oferta),
        }
        for oferta in ofertas
    ]

    asunto = f"Ofertas de trabajo de Mantenimiento - {fecha_actual}"
    mensaje = EmailMessage()
    mensaje["From"] = username
    mensaje["To"] = destinatario
    mensaje["Subject"] = asunto

    if enlaces:
        mensaje_sin_resultados = ""
    else:
        mensaje_sin_resultados = (
            f"No se encontraron nuevas ofertas de trabajo de Mantenimiento hoy - {fecha_actual}"
        )

    contenido_html = _render_template(
        plantilla,
        EmailContext(
            fecha_actual=fecha_actual,
            enlaces=enlaces,
            mensaje_sin_resultados=mensaje_sin_resultados,
        ),
    )

    if enlaces:
        texto_plano = "\n".join(link["url"] for link in enlaces)
    else:
        texto_plano = (
            f"No se encontraron nuevas ofertas de trabajo de Mantenimiento hoy - {fecha_actual}"
        )

    mensaje.set_content(texto_plano)
    mensaje.add_alternative(contenido_html, subtype="html")

    # Envío con retry y backoff exponencial
    last_exception = None
    for intento in range(1, MAX_REINTENTOS_SMTP + 1):
        try:
            with smtplib.SMTP("smtp.gmail.com", 587) as server:
                server.starttls()
                server.login(username, password)
                server.send_message(mensaje)
                logger.info(f"Correo enviado a {destinatario} con {len(enlaces)} ofertas")
                return  # Éxito, salir de la función
        except (smtplib.SMTPException, OSError, TimeoutError) as e:
            last_exception = e
            if intento < MAX_REINTENTOS_SMTP:
                delay = RETARDO_BASE_SEGUNDOS * (2 ** (intento - 1))  # 1s, 2s, 4s
                logger.warning(
                    f"Error SMTP (intento {intento}/{MAX_REINTENTOS_SMTP}), "
                    f"reintentando en {delay:.1f}s: {e}"
                )
                time.sleep(delay)
            else:
                logger.error(
                    f"Fallo envío de correo después de {MAX_REINTENTOS_SMTP} intentos: {e}"
                )

    # Si llegamos aquí, todos los intentos fallaron
    if last_exception:
        raise last_exception
