"""Tests para el PersistenceManager."""
import sqlite3
import tempfile
from datetime import UTC, datetime
from pathlib import Path

import pytest

from src.core.models import JobOffer
from src.core.persistence import PersistenceManager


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


class TestPersistenceManager:
    def test_guardar_y_obtener_ids(self, tmp_path):
        """Verifica que se pueden guardar ofertas y obtener sus IDs."""
        db_path = tmp_path / "test.db"
        csv_path = tmp_path / "test.csv"
        
        pm = PersistenceManager(
            usar_sqlite=True,
            ruta_sqlite=db_path,
            exportar_csv=False,
            ruta_csv=csv_path,
        )
        
        ofertas = [
            _crear_oferta("Oferta 1", "Empresa A", "https://a.com/1"),
            _crear_oferta("Oferta 2", "Empresa B", "https://b.com/2"),
        ]
        
        pm.guardar(ofertas)
        ids = pm.obtener_ids_existentes()
        
        assert len(ids) == 2
        for oferta in ofertas:
            assert oferta.compute_id() in ids

    def test_filtrar_nuevas_solo_retorna_no_existentes(self, tmp_path):
        """Verifica que filtrar_nuevas solo retorna ofertas no guardadas."""
        db_path = tmp_path / "test.db"
        csv_path = tmp_path / "test.csv"
        
        pm = PersistenceManager(
            usar_sqlite=True,
            ruta_sqlite=db_path,
            exportar_csv=False,
            ruta_csv=csv_path,
        )
        
        # Guardar algunas ofertas existentes
        existentes = [
            _crear_oferta("Existente 1", "Empresa A", "https://a.com/1"),
            _crear_oferta("Existente 2", "Empresa B", "https://b.com/2"),
        ]
        pm.guardar(existentes)
        
        # Intentar filtrar mezcla de existentes y nuevas
        todas = [
            existentes[0],  # Ya existe
            _crear_oferta("Nueva 1", "Empresa C", "https://c.com/3"),  # Nueva
            _crear_oferta("Nueva 2", "Empresa D", "https://d.com/4"),  # Nueva
        ]
        
        nuevas = pm.filtrar_nuevas(todas)
        
        assert len(nuevas) == 2
        titulos = {o.titulo for o in nuevas}
        assert "Nueva 1" in titulos
        assert "Nueva 2" in titulos
        assert "Existente 1" not in titulos

    def test_filtrar_nuevas_retorna_todas_si_bd_vacia(self, tmp_path):
        """Verifica que filtrar_nuevas retorna todas si no hay ofertas previas."""
        db_path = tmp_path / "test.db"
        csv_path = tmp_path / "test.csv"
        
        pm = PersistenceManager(
            usar_sqlite=True,
            ruta_sqlite=db_path,
            exportar_csv=False,
            ruta_csv=csv_path,
        )
        
        ofertas = [
            _crear_oferta("Oferta 1", "Empresa A", "https://a.com/1"),
            _crear_oferta("Oferta 2", "Empresa B", "https://b.com/2"),
        ]
        
        nuevas = pm.filtrar_nuevas(ofertas)
        
        assert len(nuevas) == 2

    def test_exportar_csv(self, tmp_path):
        """Verifica que se exporta correctamente a CSV."""
        db_path = tmp_path / "test.db"
        csv_path = tmp_path / "test.csv"
        
        pm = PersistenceManager(
            usar_sqlite=False,
            ruta_sqlite=db_path,
            exportar_csv=True,
            ruta_csv=csv_path,
        )
        
        ofertas = [
            _crear_oferta("Oferta 1", "Empresa A", "https://a.com/1"),
        ]
        
        pm.guardar(ofertas)
        
        assert csv_path.exists()
        contenido = csv_path.read_text()
        assert "Oferta 1" in contenido
        assert "Empresa A" in contenido
