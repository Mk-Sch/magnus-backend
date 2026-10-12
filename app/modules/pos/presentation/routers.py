from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db_session
from app.core.security import RoleChecker

from app.modules.pos.presentation.schemas import VentaCreateDTO, VentaResponseDTO
from app.modules.pos.infrastructure.repository import PosRepository
from app.modules.pos.application.service import VentaService

router = APIRouter(prefix="/pos", tags=["Punto de Venta"])

@router.post(
    "/sales", 
    response_model=VentaResponseDTO, 
    status_code=201,
    dependencies=[Depends(RoleChecker(["CAJERO", "ADMINISTRADOR"]))]
)
async def create_sale(
    request: VentaCreateDTO,
    # Inyectamos el JWT decodificado directamente para extraer el ID del usuario
    token_payload: dict = Depends(RoleChecker(["CAJERO", "ADMINISTRADOR"])),
    session: AsyncSession = Depends(get_db_session)
):
    # Extraer id_usuario del claim 'sub' del JWT
    id_usuario = int(token_payload.get("sub"))
    
    repo = PosRepository(session)
    service = VentaService(repo)
    
    id_venta = await service.registrar_venta(id_usuario, request)
    
    # El commit es fundamental aquí para consolidar la transacción del SP
    await session.commit()
    
    return VentaResponseDTO(id_venta=id_venta)