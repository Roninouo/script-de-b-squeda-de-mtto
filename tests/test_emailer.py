"""Tests para el módulo de envío de correo electrónico."""
from datetime import UTC, datetime
from unittest.mock import MagicMock, patch

import pytest

from src.core.models import JobOffer
from src.utils.emailer import enviar_correo, MAX_REINTENTOS_SMTP


def _oferta_mock() -> JobOffer:
    return JobOffer(
        titulo="Gerente de Mantenimiento",
        empresa="ACME Corp",
        url="https://ejemplo.com/oferta",
        fuente="indeed",
        ubicacion="Ciudad de México",
        modalidad="presencial",
        tipo_contrato="Tiempo completo",
        seniority="Senior",
        salario_min=45000,
        salario_max=55000,
        moneda="MXN",
        fecha_publicacion=datetime.now(UTC),
        descripcion_resumen="Responsable de mantenimiento industrial",
    )


@patch.dict("os.environ", {"GMAIL_USERNAME": "test@gmail.com", "GMAIL_APP_PASSWORD": "testpass"})
@patch("src.utils.emailer.smtplib.SMTP")
def test_enviar_correo_exitoso(mock_smtp):
    """Test que el correo se envía correctamente en el primer intento."""
    mock_server = MagicMock()
    mock_smtp.return_value.__enter__.return_value = mock_server

    enviar_correo(
        ofertas=[_oferta_mock()],
        plantilla="correo_basico.html",
        fecha_actual="2026-01-24",
        destinatario="destino@ejemplo.com",
    )

    mock_server.starttls.assert_called_once()
    mock_server.login.assert_called_once_with("test@gmail.com", "testpass")
    mock_server.send_message.assert_called_once()


@patch.dict("os.environ", {"GMAIL_USERNAME": "test@gmail.com", "GMAIL_APP_PASSWORD": "testpass"})
@patch("src.utils.emailer.time.sleep")
@patch("src.utils.emailer.smtplib.SMTP")
def test_retry_en_fallo_smtp(mock_smtp, mock_sleep):
    """Test que se reintenta con backoff cuando falla SMTP."""
    import smtplib

    mock_server = MagicMock()
    # Falla las primeras 2 veces, éxito en la tercera
    mock_server.send_message.side_effect = [
        smtplib.SMTPException("Error temporal"),
        smtplib.SMTPException("Error temporal"),
        None,  # Éxito
    ]
    mock_smtp.return_value.__enter__.return_value = mock_server

    enviar_correo(
        ofertas=[_oferta_mock()],
        plantilla="correo_basico.html",
        fecha_actual="2026-01-24",
        destinatario="destino@ejemplo.com",
    )

    # Debe haber 3 intentos (2 fallos + 1 éxito)
    assert mock_server.send_message.call_count == 3
    # Debe haber 2 sleeps (después del 1er y 2do fallo)
    assert mock_sleep.call_count == 2
    # Verificar backoff exponencial: 1s, 2s
    mock_sleep.assert_any_call(1.0)
    mock_sleep.assert_any_call(2.0)


@patch.dict("os.environ", {"GMAIL_USERNAME": "test@gmail.com", "GMAIL_APP_PASSWORD": "testpass"})
@patch("src.utils.emailer.time.sleep")
@patch("src.utils.emailer.smtplib.SMTP")
def test_fallo_despues_de_todos_los_reintentos(mock_smtp, mock_sleep):
    """Test que se lanza excepción después de agotar todos los reintentos."""
    import smtplib

    mock_server = MagicMock()
    # Falla siempre
    error = smtplib.SMTPException("Error persistente")
    mock_server.send_message.side_effect = error
    mock_smtp.return_value.__enter__.return_value = mock_server

    with pytest.raises(smtplib.SMTPException):
        enviar_correo(
            ofertas=[_oferta_mock()],
            plantilla="correo_basico.html",
            fecha_actual="2026-01-24",
            destinatario="destino@ejemplo.com",
        )

    # Debe haber intentado MAX_REINTENTOS_SMTP veces
    assert mock_server.send_message.call_count == MAX_REINTENTOS_SMTP


@patch.dict("os.environ", {"GMAIL_USERNAME": "", "GMAIL_APP_PASSWORD": ""})
def test_omite_envio_sin_credenciales():
    """Test que no intenta enviar si no hay credenciales configuradas."""
    # No debe lanzar excepción, solo omitir el envío
    enviar_correo(
        ofertas=[_oferta_mock()],
        plantilla="correo_basico.html",
        fecha_actual="2026-01-24",
        destinatario="destino@ejemplo.com",
    )
    # Si llegamos aquí sin excepción, el test pasa


@patch.dict("os.environ", {"GMAIL_USERNAME": "test@gmail.com", "GMAIL_APP_PASSWORD": "testpass"})
@patch("src.utils.emailer.time.sleep")
@patch("src.utils.emailer.smtplib.SMTP")
def test_retry_en_timeout(mock_smtp, mock_sleep):
    """Test que se reintenta en caso de TimeoutError."""
    mock_server = MagicMock()
    # Timeout en primer intento, éxito en segundo
    mock_server.send_message.side_effect = [
        TimeoutError("Connection timed out"),
        None,
    ]
    mock_smtp.return_value.__enter__.return_value = mock_server

    enviar_correo(
        ofertas=[_oferta_mock()],
        plantilla="correo_basico.html",
        fecha_actual="2026-01-24",
        destinatario="destino@ejemplo.com",
    )

    assert mock_server.send_message.call_count == 2
    mock_sleep.assert_called_once_with(1.0)
