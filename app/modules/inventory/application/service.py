from fastapi import HTTPException, status
from app.modules.inventory.infrastructure.repository import InventoryRepository
from app.modules.inventory.infrastructure.models import ProductoModel
from app.modules.inventory.presentation.schemas import ProductoCreateDTO
from app.modules.inventory.infrastructure.repository import CategoriaRepository
from app.modules.inventory.presentation.schemas import CategoriaCreateDTO, CategoriaUpdateDTO
from app.modules.inventory.infrastructure.models import CategoriaModel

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

class CategoriaService:
    def __init__(self, repository: CategoriaRepository):
        self.repository = repository

    async def create_categoria(self, dto: CategoriaCreateDTO) -> CategoriaModel:
        if await self.repository.check_name_exists(dto.nombre):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"La categoría '{dto.nombre}' ya existe."
            )
            
        nueva_categoria = CategoriaModel(
            nombre=dto.nombre.strip(),
            descripcion=dto.descripcion.strip() if dto.descripcion else None
        )
        return await self.repository.create(nueva_categoria)

    async def update_categoria(self, id_categoria: int, dto: CategoriaUpdateDTO) -> CategoriaModel:
        categoria = await self.repository.get_by_id(id_categoria)
        if not categoria:
            raise HTTPException(status_code=404, detail="Categoría no encontrada.")

        # Si el usuario quiere cambiar el nombre, validamos que no colisione con uno existente
        if dto.nombre and dto.nombre.lower() != categoria.nombre.lower():
            if await self.repository.check_name_exists(dto.nombre):
                raise HTTPException(status_code=409, detail="El nombre ya está en uso por otra categoría.")
            categoria.nombre = dto.nombre.strip()
            
        if dto.descripcion is not None:
            categoria.descripcion = dto.descripcion.strip()

        # Retornamos el objeto modificado; el commit se hará en el Router (Unit of Work)
        return categoria

    async def toggle_estado_categoria(self, id_categoria: int, estado: bool) -> CategoriaModel:
        """Habilita o deshabilita (Soft Delete) una categoría"""
        categoria = await self.repository.get_by_id(id_categoria)
        if not categoria:
            raise HTTPException(status_code=404, detail="Categoría no encontrada.")
            
        categoria.estado = estado
        return categoria