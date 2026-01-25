"""Modelos de dominio para ofertas de trabajo."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Dict, Optional


@dataclass(slots=True)
class JobOffer:
    titulo: str
    empresa: str
    url: str
    fuente: str
    ubicacion: str
    modalidad: Optional[str]
    tipo_contrato: Optional[str]
    seniority: Optional[str]
    salario_min: Optional[float]
    salario_max: Optional[float]
    moneda: Optional[str]
    fecha_publicacion: Optional[datetime]
    descripcion_resumen: Optional[str] = None
    raw: Dict[str, str] = field(default_factory=dict)
    scraped_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def compute_id(self) -> str:
        base = f"{self.titulo}|{self.empresa}|{self.url}|{self.fuente}"
        return hashlib.sha256(base.lower().encode("utf-8")).hexdigest()
