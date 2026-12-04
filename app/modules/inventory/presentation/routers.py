import jwt
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional
from app.core.database import get_db_session
from fastapi.security import OAuth2PasswordBearer
from app.core.config import settings
from fastapi import HTTPException, status
from app.modules.inventory.presentation.schemas import MovimientoKardexDTO, TipoMovimientoEnum
from app.modules.inventory.presentation.schemas import ProductoCreateDTO, ProductoResponseDTO, AlertaStockDTO
from app.modules.inventory.infrastructure.repository import InventoryRepository
from app.modules.inventory.application.service import InventoryService
from app.core.security import RoleChecker

from app.modules.inventory.presentation.schemas import CategoriaCreateDTO, CategoriaUpdateDTO, CategoriaResponseDTO
from app.modules.inventory.infrastructure.repository import CategoriaRepository
from app.modules.inventory.application.service import CategoriaService

from app.modules.inventory.presentation.schemas import (
    ProductoUpdateDTO,
    StockMovimientoCreateDTO,
    StockMovimientoResponseDTO
)

router = APIRouter(prefix="/inventory", tags=["Inventario"])

def _map_producto_dto(producto) -> ProductoResponseDTO:
    dto = ProductoResponseDTO.model_validate(producto)
    dto.nombre_categoria = producto.categoria.nombre if producto.categoria else "Sin Categoría"
    return dto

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
    search: Optional[str] = Query(None, min_length=2, description="Búsqueda por nombre o código de barras"),
    include_inactive: bool = Query(False, description="Incluir productos deshabilitados"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    session: AsyncSession = Depends(get_db_session)
):
    repo = InventoryRepository(session)
    productos = await repo.search_productos(skip, limit, search, include_inactive)
    return [_map_producto_dto(p) for p in productos]

@router.get(
    "/products/{id_producto}",
    response_model=ProductoResponseDTO,
    dependencies=[Depends(RoleChecker(["CAJERO", "ALMACENERO", "ADMINISTRADOR"]))]
)
async def get_product(
    id_producto: int,
    session: AsyncSession = Depends(get_db_session)
):
    repo = InventoryRepository(session)
    service = InventoryService(repo)
    producto = await service.get_producto(id_producto)
    return _map_producto_dto(producto)


@router.put(
    "/products/{id_producto}",
    response_model=ProductoResponseDTO,
    dependencies=[Depends(RoleChecker(["ALMACENERO", "ADMINISTRADOR"]))]
)
async def update_product(
    id_producto: int,
    request: ProductoUpdateDTO,
    session: AsyncSession = Depends(get_db_session)
):
    repo = InventoryRepository(session)
    service = InventoryService(repo)
    await service.update_producto(id_producto, request)
    await session.commit()
    # Recargamos con la relación de categoría actualizada
    producto_actualizado = await repo.get_by_id(id_producto)
    return _map_producto_dto(producto_actualizado)


@router.patch(
    "/products/{id_producto}/disable",
    response_model=ProductoResponseDTO,
    dependencies=[Depends(RoleChecker(["ALMACENERO", "ADMINISTRADOR"]))]
)
async def disable_product(
    id_producto: int,
    session: AsyncSession = Depends(get_db_session)
):
    repo = InventoryRepository(session)
    service = InventoryService(repo)
    producto = await service.toggle_estado_producto(id_producto, estado=False)
    await session.commit()
    return _map_producto_dto(producto)


@router.patch(
    "/products/{id_producto}/enable",
    response_model=ProductoResponseDTO,
    dependencies=[Depends(RoleChecker(["ALMACENERO", "ADMINISTRADOR"]))]
)
async def enable_product(
    id_producto: int,
    session: AsyncSession = Depends(get_db_session)
):
    repo = InventoryRepository(session)
    service = InventoryService(repo)
    producto = await service.toggle_estado_producto(id_producto, estado=True)
    await session.commit()
    return _map_producto_dto(producto)


@router.post(
    "/products/{id_producto}/stock",
    response_model=StockMovimientoResponseDTO,
    status_code=201
)
async def register_stock_movement(
    id_producto: int,
    request: StockMovimientoCreateDTO,
    token_payload: dict = Depends(RoleChecker(["ALMACENERO", "ADMINISTRADOR"])),
    session: AsyncSession = Depends(get_db_session)
):
    id_usuario = int(token_payload.get("sub"))
    repo = InventoryRepository(session)
    service = InventoryService(repo)

    resultado = await service.registrar_movimiento_stock(id_producto, id_usuario, request)
    await session.commit()
    return StockMovimientoResponseDTO(**resultado)

@router.get(
    "/alerts", 
    response_model=List[AlertaStockDTO],
    dependencies=[Depends(RoleChecker(["ALMACENERO", "ADMINISTRADOR"]))]
)
async def get_inventory_alerts(session: AsyncSession = Depends(get_db_session)):
    repo = InventoryRepository(session)
    alertas = await repo.get_stock_alerts()
    return alertas

@router.get(
    "/kardex",
    response_model=List[MovimientoKardexDTO],
    dependencies=[Depends(RoleChecker(["ALMACENERO", "ADMINISTRADOR"]))]
)
async def get_kardex(
    id_producto: Optional[int] = Query(None, gt=0, description="Filtrar por ID de producto (Opcional)"),
    tipo_movimiento: Optional[TipoMovimientoEnum] = Query(None, description="Filtrar por tipo de movimiento (Opcional)"),
    skip: int = Query(0, ge=0, description="Registros a saltar (paginación)"),
    limit: int = Query(50, ge=1, le=100, description="Cantidad de registros por página"),
    session: AsyncSession = Depends(get_db_session)
):
    repo = InventoryRepository(session)
    tipo_val = tipo_movimiento.value if tipo_movimiento else None
    movimientos = await repo.get_kardex_history(
        id_producto=id_producto,
        tipo_movimiento=tipo_val,
        skip=skip,
        limit=limit
    )
    return movimientos

@router.post(
    "/categories", 
    response_model=CategoriaResponseDTO,
    status_code=201,
    dependencies=[Depends(RoleChecker(["ALMACENERO", "ADMINISTRADOR"]))]
)
async def create_category(
    request: CategoriaCreateDTO,
    session: AsyncSession = Depends(get_db_session)
):
    repo = CategoriaRepository(session)
    service = CategoriaService(repo)
    
    categoria = await service.create_categoria(request)
    await session.commit()
    return categoria

@router.get(
    "/categories", 
    response_model=List[CategoriaResponseDTO],
    dependencies=[Depends(RoleChecker(["CAJERO", "ALMACENERO", "ADMINISTRADOR"]))]
)
async def list_categories(
    include_inactive: bool = Query(False, description="Incluir categorías deshabilitadas"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, le=100),
    session: AsyncSession = Depends(get_db_session)
):
    repo = CategoriaRepository(session)
    categorias = await repo.get_all(skip, limit, include_inactive)
    return categorias

@router.put(
    "/categories/{id_categoria}", 
    response_model=CategoriaResponseDTO,
    dependencies=[Depends(RoleChecker(["ALMACENERO", "ADMINISTRADOR"]))]
)
async def update_category(
    id_categoria: int,
    request: CategoriaUpdateDTO,
    session: AsyncSession = Depends(get_db_session)
):
    repo = CategoriaRepository(session)
    service = CategoriaService(repo)
    
    categoria = await service.update_categoria(id_categoria, request)
    await session.commit()
    return categoria

@router.patch(
    "/categories/{id_categoria}/disable", 
    response_model=CategoriaResponseDTO,
    dependencies=[Depends(RoleChecker(["ALMACENERO", "ADMINISTRADOR"]))]
)
async def disable_category(
    id_categoria: int,
    session: AsyncSession = Depends(get_db_session)
):
    repo = CategoriaRepository(session)
    service = CategoriaService(repo)
    
    # Aplicamos un "Soft Delete" (Baja Lógica) en lugar de un DELETE real de SQL
    # para no romper la integridad referencial (Kardex/Ventas).
    categoria = await service.toggle_estado_categoria(id_categoria, estado=False)
    await session.commit()
    return categoria