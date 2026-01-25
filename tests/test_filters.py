from datetime import UTC, datetime
from pathlib import Path

from src.core.filters import JobFilter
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


def test_filtra_por_salario_minimo():
    config = _config_mock()
    job_filter = JobFilter(config)

    oferta_valida = JobOffer(
        titulo="Gerente de Mantenimiento",
        empresa="ACME",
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
        descripcion_resumen="Responsable de mantenimiento",
    )

    oferta_invalida = JobOffer(
        titulo="Supervisor de Mantenimiento",
        empresa="ACME",
        url="https://ejemplo.com/oferta2",
        fuente="indeed",
        ubicacion="Monterrey",
        modalidad="presencial",
        tipo_contrato="Tiempo completo",
        seniority="Senior",
        salario_min=35000,
        salario_max=36000,
        moneda="MXN",
    fecha_publicacion=datetime.now(UTC),
        descripcion_resumen="Responsable de mantenimiento",
    )

    resultados = job_filter.filtrar([oferta_valida, oferta_invalida])

    assert len(resultados) == 1
    assert resultados[0].url == oferta_valida.url


def test_filtra_url_vacia():
    """Test que ofertas con URL vacía son descartadas."""
    config = _config_mock()
    job_filter = JobFilter(config)

    oferta_url_vacia = JobOffer(
        titulo="Gerente de Mantenimiento",
        empresa="ACME",
        url="",  # URL vacía
        fuente="indeed",
        ubicacion="Ciudad de México",
        modalidad="presencial",
        tipo_contrato="Tiempo completo",
        seniority="Senior",
        salario_min=45000,
        salario_max=55000,
        moneda="MXN",
        fecha_publicacion=datetime.now(UTC),
        descripcion_resumen="Responsable de mantenimiento",
    )

    resultados = job_filter.filtrar([oferta_url_vacia])
    assert len(resultados) == 0


def test_filtra_url_malformada():
    """Test que ofertas con URL malformada son descartadas."""
    config = _config_mock()
    job_filter = JobFilter(config)

    oferta_url_malformada = JobOffer(
        titulo="Gerente de Mantenimiento",
        empresa="ACME",
        url="not-a-valid-url",  # URL sin esquema http/https
        fuente="indeed",
        ubicacion="Ciudad de México",
        modalidad="presencial",
        tipo_contrato="Tiempo completo",
        seniority="Senior",
        salario_min=45000,
        salario_max=55000,
        moneda="MXN",
        fecha_publicacion=datetime.now(UTC),
        descripcion_resumen="Responsable de mantenimiento",
    )

    resultados = job_filter.filtrar([oferta_url_malformada])
    assert len(resultados) == 0


def test_acepta_url_valida_http():
    """Test que URLs http válidas son aceptadas."""
    config = _config_mock()
    job_filter = JobFilter(config)

    oferta_http = JobOffer(
        titulo="Técnico de Mantenimiento",
        empresa="ACME",
        url="http://ejemplo.com/oferta",
        fuente="indeed",
        ubicacion="Ciudad de México",
        modalidad="presencial",
        tipo_contrato="Tiempo completo",
        seniority="Junior",
        salario_min=45000,
        salario_max=50000,
        moneda="MXN",
        fecha_publicacion=datetime.now(UTC),
        descripcion_resumen="Técnico de mantenimiento industrial",
    )

    resultados = job_filter.filtrar([oferta_http])
    assert len(resultados) == 1


def test_acepta_url_valida_https():
    """Test que URLs https válidas son aceptadas."""
    config = _config_mock()
    job_filter = JobFilter(config)

    oferta_https = JobOffer(
        titulo="Ingeniero de Mantenimiento",
        empresa="ACME",
        url="https://ejemplo.com/oferta/123",
        fuente="indeed",
        ubicacion="Ciudad de México",
        modalidad="presencial",
        tipo_contrato="Tiempo completo",
        seniority="Mid",
        salario_min=50000,
        salario_max=60000,
        moneda="MXN",
        fecha_publicacion=datetime.now(UTC),
        descripcion_resumen="Ingeniero de mantenimiento preventivo",
    )

    resultados = job_filter.filtrar([oferta_https])
    assert len(resultados) == 1


def test_filtra_url_solo_espacios():
    """Test que ofertas con URL de solo espacios son descartadas."""
    config = _config_mock()
    job_filter = JobFilter(config)

    oferta_espacios = JobOffer(
        titulo="Gerente de Mantenimiento",
        empresa="ACME",
        url="   ",  # Solo espacios
        fuente="indeed",
        ubicacion="Ciudad de México",
        modalidad="presencial",
        tipo_contrato="Tiempo completo",
        seniority="Senior",
        salario_min=45000,
        salario_max=55000,
        moneda="MXN",
        fecha_publicacion=datetime.now(UTC),
        descripcion_resumen="Responsable de mantenimiento",
    )

    resultados = job_filter.filtrar([oferta_espacios])
    assert len(resultados) == 0
