import jwt
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List
from app.core.database import get_db_session
from fastapi.security import OAuth2PasswordBearer
from app.core.config import settings
from fastapi import HTTPException, status

from app.modules.inventory.presentation.schemas import ProductoCreateDTO, ProductoResponseDTO, AlertaStockDTO
from app.modules.inventory.infrastructure.repository import InventoryRepository
from app.modules.inventory.application.service import InventoryService
from app.core.security import RoleChecker

router = APIRouter(prefix="/inventory", tags=["Inventario"])

@router.post(
    "/products", 
    response_model=ProductoResponseDTO, 
    status_code=201,
    dependencies=[Depends(RoleChecker(["ALMACENERO", "ADMINISTRADOR"]))]
)
async def create_product(
    request: ProductoCreateDTO,
    session: AsyncSession = Depends(get_db_session)
):
    repo = InventoryRepository(session)
    service = InventoryService(repo)
    
    producto_creado = await service.register_producto(request)
    await session.commit()
    
    return producto_creado

@router.get(
    "/products", 
    response_model=List[ProductoResponseDTO],
    dependencies=[Depends(RoleChecker(["CAJERO", "ALMACENERO", "ADMINISTRADOR"]))]
)
async def list_products(
    search: str = Query(None, min_length=2, description="Búsqueda por nombre (usa índice Trigram)"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    session: AsyncSession = Depends(get_db_session)
):
    repo = InventoryRepository(session)
    productos = await repo.search_productos(skip, limit, search)
    
    # Mapeo manual para extraer el nombre de la categoría (Lazy Joined)
    result = []
    for p in productos:
        dto = ProductoResponseDTO.model_validate(p)
        dto.nombre_categoria = p.categoria.nombre if p.categoria else "Sin Categoría"
        result.append(dto)
        
    return result

@router.get(
    "/alerts", 
    response_model=List[AlertaStockDTO],
    dependencies=[Depends(RoleChecker(["ALMACENERO", "ADMINISTRADOR"]))]
)
async def get_inventory_alerts(session: AsyncSession = Depends(get_db_session)):
    repo = InventoryRepository(session)
    alertas = await repo.get_stock_alerts()
    return alertas