# app/modules/auth/presentation/routers.py
# app/modules/auth/presentation/routers.py
from fastapi import APIRouter, Depends
from fastapi.security import OAuth2PasswordRequestForm # <- Importar el Form de FastAPI
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db_session
from app.modules.auth.presentation.schemas import TokenResponseDTO, RefreshTokenRequestDTO
from app.modules.auth.infrastructure.repository import AuthRepository
from app.modules.auth.application.service import AuthService

router = APIRouter(prefix="/auth", tags=["Autenticación"])

@router.post("/login", response_model=TokenResponseDTO)
async def login(
    # Reemplazamos LoginRequestDTO por el Form estándar de OAuth2
    request: OAuth2PasswordRequestForm = Depends(), 
    session: AsyncSession = Depends(get_db_session)
):
    repo = AuthRepository(session)
    service = AuthService(repo)
    
    access_token, refresh_token = await service.authenticate_user(request.username, request.password)
    
    return TokenResponseDTO(
        access_token=access_token, 
        refresh_token=refresh_token
    )

@router.post("/refresh", response_model=TokenResponseDTO)
async def refresh_token(
    request: RefreshTokenRequestDTO,
    session: AsyncSession = Depends(get_db_session)
):
    repo = AuthRepository(session)
    service = AuthService(repo)
    
    # Validamos y generamos el nuevo par
    new_access, new_refresh = await service.refresh_access_token(request.refresh_token)
    
    return TokenResponseDTO(
        access_token=new_access, 
        refresh_token=new_refresh
    )