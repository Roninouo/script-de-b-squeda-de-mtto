"""Autenticación simple basada en PIN para uso local."""
from __future__ import annotations

import hashlib
import os
import secrets
from datetime import datetime, timedelta, UTC
from typing import Optional

from fastapi import Depends, HTTPException, status, Request
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from pydantic import BaseModel

# PIN por defecto - se puede sobrescribir con variable de entorno
DEFAULT_PIN = "1234"
# Duración de la sesión en horas
SESSION_DURATION_HOURS = 24

security = HTTPBasic(auto_error=False)


class SessionToken(BaseModel):
    """Token de sesión simple."""
    token: str
    expires_at: datetime


# Almacenamiento en memoria de sesiones activas (suficiente para uso local)
_active_sessions: dict[str, datetime] = {}


def get_configured_pin() -> str:
    """Obtiene el PIN configurado desde variable de entorno o usa el default."""
    return os.getenv("APP_PIN", DEFAULT_PIN)


def _hash_pin(pin: str) -> str:
    """Genera hash del PIN para comparación segura."""
    return hashlib.sha256(pin.encode()).hexdigest()


def verify_pin(pin: str) -> bool:
    """Verifica si el PIN proporcionado es correcto."""
    configured_pin = get_configured_pin()
    return secrets.compare_digest(_hash_pin(pin), _hash_pin(configured_pin))


def create_session() -> SessionToken:
    """Crea un nuevo token de sesión."""
    token = secrets.token_urlsafe(32)
    expires_at = datetime.now(UTC) + timedelta(hours=SESSION_DURATION_HOURS)
    _active_sessions[token] = expires_at
    return SessionToken(token=token, expires_at=expires_at)


def validate_session(token: str) -> bool:
    """Valida si un token de sesión es válido y no ha expirado."""
    if token not in _active_sessions:
        return False
    expires_at = _active_sessions[token]
    if datetime.now(UTC) > expires_at:
        # Limpiar sesión expirada
        del _active_sessions[token]
        return False
    return True


def invalidate_session(token: str) -> None:
    """Invalida un token de sesión (logout)."""
    _active_sessions.pop(token, None)


def get_token_from_request(request: Request) -> Optional[str]:
    """Extrae el token de sesión del header Authorization."""
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        return auth_header[7:]
    return None


async def require_auth(
    request: Request,
    credentials: Optional[HTTPBasicCredentials] = Depends(security),
) -> bool:
    """
    Dependencia de FastAPI que verifica autenticación.
    
    Acepta:
    - Bearer token en header Authorization
    - Basic auth con PIN como password (usuario ignorado)
    """
    # Primero intentar con Bearer token
    token = get_token_from_request(request)
    if token and validate_session(token):
        return True
    
    # Luego intentar con Basic auth (PIN como password)
    if credentials and verify_pin(credentials.password):
        return True
    
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="PIN incorrecto o sesión expirada",
        headers={"WWW-Authenticate": "Basic"},
    )


def cleanup_expired_sessions() -> int:
    """Limpia sesiones expiradas. Retorna cantidad eliminada."""
    now = datetime.now(UTC)
    expired = [token for token, exp in _active_sessions.items() if now > exp]
    for token in expired:
        del _active_sessions[token]
    return len(expired)
