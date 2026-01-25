"""Manejo de configuración para el buscador."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List

import yaml
from dotenv import load_dotenv


@dataclass
class EmailSettings:
    enviar_correo: bool
    plantilla: str


@dataclass
class PersistenciaSettings:
    usar_sqlite: bool
    ruta_sqlite: Path
    exportar_csv: bool
    ruta_csv: Path


@dataclass
class SchedulerSettings:
    hora: int
    minuto: int
    timezone: str


@dataclass
class Config:
    palabras_clave_incluir: List[str]
    palabras_clave_excluir: List[str]
    ubicaciones: List[str]
    modalidades: List[str]
    salario_minimo: int
    moneda: str
    plataformas_activas: List[str]
    limite_por_fuente: int
    notificaciones: EmailSettings
    persistencia: PersistenciaSettings
    scheduler: SchedulerSettings


def load_config(ruta_config: str | Path = "config/default_config.yaml") -> Config:
    """Carga el archivo de configuración YAML y variables de entorno."""
    load_dotenv()

    ruta = Path(ruta_config)
    if not ruta.exists():
        raise FileNotFoundError(f"No se encontró el archivo de configuración en {ruta}")

    with ruta.open("r", encoding="utf-8") as archivo:
        contenido: Dict[str, Any] = yaml.safe_load(archivo)

    email_cfg = contenido.get("notificaciones", {})
    persist_cfg = contenido.get("persistencia", {})
    scheduler_cfg = contenido.get("frecuencia_diaria", {})

    return Config(
        palabras_clave_incluir=[p.lower() for p in contenido.get("palabras_clave_incluir", [])],
        palabras_clave_excluir=[p.lower() for p in contenido.get("palabras_clave_excluir", [])],
        ubicaciones=[u.lower() for u in contenido.get("ubicaciones", [])],
        modalidades=[m.lower() for m in contenido.get("modalidades", [])],
        salario_minimo=contenido.get("salario_minimo", 0),
        moneda=contenido.get("moneda", "MXN"),
        plataformas_activas=contenido.get("plataformas_activas", []),
        limite_por_fuente=int(contenido.get("limite_por_fuente", 50)),
        notificaciones=EmailSettings(
            enviar_correo=bool(email_cfg.get("enviar_correo", False)),
            plantilla=email_cfg.get("plantilla", "correo_basico.html"),
        ),
        persistencia=PersistenciaSettings(
            usar_sqlite=bool(persist_cfg.get("usar_sqlite", False)),
            ruta_sqlite=Path(persist_cfg.get("ruta_sqlite", "data/ofertas.db")),
            exportar_csv=bool(persist_cfg.get("exportar_csv", False)),
            ruta_csv=Path(persist_cfg.get("ruta_csv", "exports/ofertas.csv")),
        ),
        scheduler=SchedulerSettings(
            hora=int(scheduler_cfg.get("hora", 10)),
            minuto=int(scheduler_cfg.get("minuto", 0)),
            timezone=scheduler_cfg.get("timezone", os.getenv("TIMEZONE", "America/Mexico_City")),
        ),
    )
