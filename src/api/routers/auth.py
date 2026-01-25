"""Router de autenticación."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, status

from ..auth import verify_pin, create_session, invalidate_session, get_configured_pin
from ..schemas import LoginRequest, LoginResponse, MensajeResponse

router = APIRouter(prefix="/auth", tags=["Autenticación"])


@router.post("/login", response_model=LoginResponse)
async def login(request: LoginRequest) -> LoginResponse:
    """
    Inicia sesión con PIN.
    
    El PIN por defecto es '1234'. Se puede cambiar con la variable
    de entorno APP_PIN.
    """
    if not verify_pin(request.pin):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="PIN incorrecto",
        )
    
    session = create_session()
    return LoginResponse(
        token=session.token,
        expires_at=session.expires_at,
    )


@router.post("/logout", response_model=MensajeResponse)
async def logout(token: str) -> MensajeResponse:
    """Cierra la sesión actual."""
    invalidate_session(token)
    return MensajeResponse(mensaje="Sesión cerrada correctamente")


@router.get("/verificar", response_model=MensajeResponse)
async def verificar_pin_configurado() -> MensajeResponse:
    """Verifica si hay un PIN configurado (no revela el PIN)."""
    pin = get_configured_pin()
    es_default = pin == "1234"
    return MensajeResponse(
        mensaje="PIN configurado" + (" (usando PIN por defecto)" if es_default else ""),
        exito=True,
    )
