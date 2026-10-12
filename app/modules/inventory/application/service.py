from fastapi import HTTPException, status
from app.modules.inventory.infrastructure.repository import InventoryRepository
from app.modules.inventory.infrastructure.models import ProductoModel
from app.modules.inventory.presentation.schemas import ProductoCreateDTO

class InventoryService:
    def __init__(self, repository: InventoryRepository):
        self.repository = repository

    async def register_producto(self, dto: ProductoCreateDTO) -> ProductoModel:
        # Validación de negocio: Código de barras único
        exists = await self.repository.check_codigo_barras_exists(dto.codigo_barras)
        if exists:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"El producto con código de barras '{dto.codigo_barras}' ya existe."
            )
        
        # Mapeo DTO -> Modelo ORM
        nuevo_producto = ProductoModel(
            codigo_barras=dto.codigo_barras,
            nombre=dto.nombre.upper(), # Estandarización
            id_categoria=dto.id_categoria,
            precio_venta=dto.precio_venta,
            precio_compra=dto.precio_compra,
            stock_actual=dto.stock_actual,
            stock_minimo=dto.stock_minimo
        )
        
        # El commit real se maneja en el Dependency Injection o Endpoint
        return await self.repository.create_producto(nuevo_producto)