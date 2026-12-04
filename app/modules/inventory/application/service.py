from fastapi import HTTPException, status
from app.modules.inventory.infrastructure.repository import InventoryRepository
from app.modules.inventory.infrastructure.models import ProductoModel
from app.modules.inventory.presentation.schemas import ProductoCreateDTO
from app.modules.inventory.infrastructure.repository import CategoriaRepository
from app.modules.inventory.presentation.schemas import CategoriaCreateDTO, CategoriaUpdateDTO
from app.modules.inventory.infrastructure.models import CategoriaModel
from app.modules.inventory.presentation.schemas import (
    ProductoUpdateDTO,
    StockMovimientoCreateDTO,
    TipoMovimientoManualEnum
)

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

    async def get_producto(self, id_producto: int) -> ProductoModel:
        producto = await self.repository.get_by_id(id_producto)
        if not producto:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Producto con ID {id_producto} no encontrado."
            )
        return producto

    async def update_producto(self, id_producto: int, dto: ProductoUpdateDTO) -> ProductoModel:
        producto = await self.get_producto(id_producto)

        if dto.codigo_barras is not None:
            codigo = dto.codigo_barras.strip()
            if codigo != producto.codigo_barras:
                if await self.repository.check_barcode_exists(codigo, exclude_id=id_producto):
                    raise HTTPException(
                        status_code=status.HTTP_409_CONFLICT,
                        detail=f"El código de barras '{codigo}' ya pertenece a otro producto."
                    )
                producto.codigo_barras = codigo

        if dto.id_categoria is not None and dto.id_categoria != producto.id_categoria:
            categoria = await self.repository.get_categoria_by_id(dto.id_categoria)
            if not categoria:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Categoría con ID {dto.id_categoria} no encontrada."
                )
            if not categoria.estado:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="No se puede asignar una categoría deshabilitada."
                )
            producto.id_categoria = dto.id_categoria

        if dto.nombre is not None:
            producto.nombre = dto.nombre.strip()
        if dto.precio_venta is not None:
            producto.precio_venta = dto.precio_venta
        if dto.precio_compra is not None:
            producto.precio_compra = dto.precio_compra
        if dto.stock_minimo is not None:
            producto.stock_minimo = dto.stock_minimo

        return producto

    async def toggle_estado_producto(self, id_producto: int, estado: bool) -> ProductoModel:
        producto = await self.get_producto(id_producto)
        producto.estado = estado
        return producto

    async def registrar_movimiento_stock(
        self,
        id_producto: int,
        id_usuario: int,
        dto: StockMovimientoCreateDTO
    ) -> dict:
        # Bloqueo pesimista (FOR UPDATE) para evitar race conditions con el POS
        producto = await self.repository.get_by_id_for_update(id_producto)
        if not producto:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Producto con ID {id_producto} no encontrado."
            )

        if not producto.estado:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No se pueden registrar movimientos de stock en un producto deshabilitado."
            )

        delta = (
            -dto.cantidad
            if dto.tipo_movimiento == TipoMovimientoManualEnum.AJUSTE_NEGATIVO
            else dto.cantidad
        )

        stock_anterior = producto.stock_actual
        stock_nuevo = stock_anterior + delta

        if stock_nuevo < 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Stock insuficiente para realizar el ajuste. Stock actual: {stock_anterior}."
            )

        producto.stock_actual = stock_nuevo

        id_movimiento = await self.repository.insert_kardex_movement(
            id_producto=producto.id_producto,
            id_usuario=id_usuario,
            tipo_movimiento=dto.tipo_movimiento.value,
            cantidad=delta,
            stock_anterior=stock_anterior,
            stock_nuevo=stock_nuevo,
            observacion=dto.observacion.strip()
        )

        return {
            "id_movimiento": id_movimiento,
            "id_producto": producto.id_producto,
            "producto": producto.nombre,
            "tipo_movimiento": dto.tipo_movimiento.value,
            "cantidad": delta,
            "stock_anterior": stock_anterior,
            "stock_nuevo": stock_nuevo,
            "observacion": dto.observacion.strip()
        }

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