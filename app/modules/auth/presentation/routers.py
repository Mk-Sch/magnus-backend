# app/modules/auth/presentation/routers.py
# app/modules/auth/presentation/routers.py
from fastapi import APIRouter, Depends
from fastapi.security import OAuth2PasswordRequestForm # <- Importar el Form de FastAPI
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db_session
from app.modules.auth.presentation.schemas import TokenResponseDTO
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
    
    # OAuth2PasswordRequestForm captura el input en request.username (que usaremos como identifier)
    token = await service.authenticate_user(request.username, request.password)
    
    return TokenResponseDTO(access_token=token)