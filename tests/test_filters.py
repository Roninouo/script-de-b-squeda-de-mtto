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
