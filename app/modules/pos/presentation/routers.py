from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db_session
from app.core.security import RoleChecker

from app.modules.pos.infrastructure.repository import PosRepository, ClienteRepository
from app.modules.pos.application.service import VentaService, ClienteService

from typing import List, Optional
from app.modules.pos.presentation.schemas import (
    VentaCreateDTO, 
    VentaResponseDTO,
    ClienteCreateDTO,
    ClienteUpdateDTO,
    ClienteResponseDTO,
    TipoDocumentoEnum
)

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

# ==========================================
# ENDPOINTS DE CLIENTES
# ==========================================

@router.post(
    "/customers",
    response_model=ClienteResponseDTO,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(RoleChecker(["CAJERO", "ADMINISTRADOR"]))]
)
async def create_customer(
    request: ClienteCreateDTO,
    session: AsyncSession = Depends(get_db_session)
):
    repo = ClienteRepository(session)
    service = ClienteService(repo)
    cliente = await service.create_cliente(request)
    await session.commit()
    return cliente


@router.get(
    "/customers",
    response_model=List[ClienteResponseDTO],
    dependencies=[Depends(RoleChecker(["CAJERO", "ADMINISTRADOR"]))]
)
async def list_customers(
    search: Optional[str] = Query(None, min_length=2, description="Buscar por N° documento o nombre/razón social"),
    tipo_documento: Optional[TipoDocumentoEnum] = Query(None, description="Filtrar por tipo de documento"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    session: AsyncSession = Depends(get_db_session)
):
    repo = ClienteRepository(session)
    service = ClienteService(repo)
    return await service.list_clientes(skip, limit, search, tipo_documento)


@router.get(
    "/customers/{id_cliente}",
    response_model=ClienteResponseDTO,
    dependencies=[Depends(RoleChecker(["CAJERO", "ADMINISTRADOR"]))]
)
async def get_customer(
    id_cliente: int,
    session: AsyncSession = Depends(get_db_session)
):
    repo = ClienteRepository(session)
    service = ClienteService(repo)
    return await service.get_cliente(id_cliente)


@router.put(
    "/customers/{id_cliente}",
    response_model=ClienteResponseDTO,
    dependencies=[Depends(RoleChecker(["CAJERO", "ADMINISTRADOR"]))]
)
async def update_customer(
    id_cliente: int,
    request: ClienteUpdateDTO,
    session: AsyncSession = Depends(get_db_session)
):
    repo = ClienteRepository(session)
    service = ClienteService(repo)
    cliente = await service.update_cliente(id_cliente, request)
    await session.commit()
    await session.refresh(cliente)
    return cliente


@router.delete(
    "/customers/{id_cliente}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(RoleChecker(["ADMINISTRADOR"]))]
)
async def delete_customer(
    id_cliente: int,
    session: AsyncSession = Depends(get_db_session)
):
    repo = ClienteRepository(session)
    service = ClienteService(repo)
    await service.delete_cliente(id_cliente)
    await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)