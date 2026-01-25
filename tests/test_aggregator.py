"""Tests para el Aggregator y deduplicación."""
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from src.core.aggregator import Aggregator
from src.core.models import JobOffer
from src.utils.config import Config, EmailSettings, PersistenciaSettings, SchedulerSettings


def _config_mock() -> Config:
    return Config(
        palabras_clave_incluir=["mantenimiento"],
        palabras_clave_excluir=[],
        ubicaciones=["mexico"],
        modalidades=[],
        salario_minimo=40000,
        moneda="MXN",
        plataformas_activas=["indeed"],
        limite_por_fuente=10,
        notificaciones=EmailSettings(enviar_correo=False, plantilla="correo_basico.html"),
        persistencia=PersistenciaSettings(
            usar_sqlite=False,
            ruta_sqlite=Path("data/test.db"),
            exportar_csv=False,
            ruta_csv=Path("exports/test.csv"),
        ),
        scheduler=SchedulerSettings(hora=10, minuto=0, timezone="America/Mexico_City"),
    )


def _crear_oferta(titulo: str, empresa: str, url: str, salario: int = 50000) -> JobOffer:
    return JobOffer(
        titulo=titulo,
        empresa=empresa,
        url=url,
        fuente="test",
        ubicacion="México",
        modalidad="presencial",
        tipo_contrato="Tiempo completo",
        seniority="Senior",
        salario_min=salario,
        salario_max=salario + 10000,
        moneda="MXN",
        fecha_publicacion=datetime.now(UTC),
        descripcion_resumen="Descripción de prueba",
    )


def test_deduplicar_elimina_duplicados():
    """Verifica que la deduplicación elimina ofertas con el mismo ID."""
    oferta1 = _crear_oferta("Gerente Mantenimiento", "ACME", "https://example.com/1")
    oferta2_duplicada = _crear_oferta("Gerente Mantenimiento", "ACME", "https://example.com/1")
    oferta3_diferente = _crear_oferta("Técnico Mantenimiento", "XYZ", "https://example.com/2")

    resultado = Aggregator._deduplicar([oferta1, oferta2_duplicada, oferta3_diferente])

    assert len(resultado) == 2
    titulos = {o.titulo for o in resultado}
    assert "Gerente Mantenimiento" in titulos
    assert "Técnico Mantenimiento" in titulos


def test_deduplicar_mantiene_todas_si_no_hay_duplicados():
    """Verifica que no se eliminan ofertas únicas."""
    ofertas = [
        _crear_oferta("Oferta 1", "Empresa A", "https://a.com/1"),
        _crear_oferta("Oferta 2", "Empresa B", "https://b.com/2"),
        _crear_oferta("Oferta 3", "Empresa C", "https://c.com/3"),
    ]

    resultado = Aggregator._deduplicar(ofertas)

    assert len(resultado) == 3


def test_aggregator_maneja_error_conector():
    """Verifica que el aggregator continúa si un conector falla."""
    config = _config_mock()
    config.plataformas_activas = ["conector_inexistente"]
    
    aggregator = Aggregator(config)
    # No debe lanzar excepción, solo loggear el error
    resultado = aggregator.recolectar()
    
    assert resultado == []
