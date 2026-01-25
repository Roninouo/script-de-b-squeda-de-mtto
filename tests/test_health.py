"""Tests para el módulo de health checks."""
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from src.core.health import ConnectorHealth, HealthChecker, HealthReport
from src.utils.config import Config, EmailSettings, PersistenciaSettings, SchedulerSettings


def _config_mock() -> Config:
    return Config(
        palabras_clave_incluir=["mantenimiento"],
        palabras_clave_excluir=[],
        ubicaciones=["mexico"],
        modalidades=[],
        salario_minimo=40000,
        moneda="MXN",
        plataformas_activas=["indeed", "computrabajo"],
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


class TestHealthReport:
    def test_resumen_formateado(self):
        """Verifica que el resumen se genera correctamente."""
        reporte = HealthReport(
            timestamp=datetime(2026, 1, 24, 10, 0, 0, tzinfo=UTC),
            conectores=[
                ConnectorHealth(
                    nombre="indeed",
                    funcionando=True,
                    ofertas_encontradas=5,
                    ultimo_check=datetime.now(UTC),
                    tiempo_respuesta_ms=150.0,
                ),
                ConnectorHealth(
                    nombre="computrabajo",
                    funcionando=False,
                    ofertas_encontradas=0,
                    ultimo_check=datetime.now(UTC),
                    error="Timeout",
                    tiempo_respuesta_ms=5000.0,
                ),
            ],
            total_ofertas=5,
            conectores_activos=1,
            conectores_fallidos=1,
        )
        
        resumen = reporte.resumen()
        
        assert "Health Check" in resumen
        assert "indeed" in resumen
        assert "computrabajo" in resumen
        assert "Timeout" in resumen


class TestHealthChecker:
    def test_alertar_conectores_fallidos(self):
        """Verifica que se identifican correctamente los conectores fallidos."""
        config = _config_mock()
        checker = HealthChecker(config)
        
        reporte = HealthReport(
            timestamp=datetime.now(UTC),
            conectores=[
                ConnectorHealth(
                    nombre="indeed",
                    funcionando=True,
                    ofertas_encontradas=5,
                    ultimo_check=datetime.now(UTC),
                ),
                ConnectorHealth(
                    nombre="computrabajo",
                    funcionando=False,
                    ofertas_encontradas=0,
                    ultimo_check=datetime.now(UTC),
                    error="Error de conexión",
                ),
            ],
        )
        
        fallidos = checker.alertar_conectores_fallidos(reporte)
        
        assert len(fallidos) == 1
        assert "computrabajo" in fallidos
        assert "indeed" not in fallidos

    def test_verificar_conector_inexistente(self):
        """Verifica que se maneja correctamente un conector que no existe."""
        config = _config_mock()
        checker = HealthChecker(config)
        
        health = checker.verificar_conector("conector_que_no_existe")
        
        assert health.funcionando is False
        assert health.error is not None
        assert "conector_que_no_existe" in health.nombre
