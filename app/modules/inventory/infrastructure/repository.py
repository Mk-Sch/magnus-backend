from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, text
from app.modules.inventory.infrastructure.models import ProductoModel
from app.modules.auth.infrastructure.models import UsuarioModel 
from sqlalchemy.orm import aliased, joinedload, noload
from typing import Optional
from app.modules.inventory.infrastructure.models import CategoriaModel

class InventoryRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def check_codigo_barras_exists(self, codigo_barras: str) -> bool:
        stmt = select(ProductoModel.id_producto).where(ProductoModel.codigo_barras == codigo_barras)
        result = await self.session.execute(stmt)
        return result.scalars().first() is not None

    async def create_producto(self, producto: ProductoModel) -> ProductoModel:
        self.session.add(producto)
        await self.session.flush() # Obtiene el ID sin hacer commit final
        await self.session.refresh(producto)
        return producto

    async def search_productos(self, skip: int, limit: int, search_term: str = None):
        stmt = select(ProductoModel).where(ProductoModel.estado == True)
        
        # Aprovecha el índice pg_trgm con ILIKE
        if search_term:
            stmt = stmt.where(ProductoModel.nombre.ilike(f"%{search_term}%"))
            
        stmt = stmt.offset(skip).limit(limit)
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_stock_alerts(self):
        # Consulta directa a la vista materializada/lógica del DBA
        stmt = text("""
            SELECT id_producto, codigo_barras, producto, categoria, 
                   stock_actual, stock_minimo, deficit_stock, nivel_alerta 
            FROM inventory.v_alertas_stock_minimo
            ORDER BY deficit_stock DESC
        """)
        result = await self.session.execute(stmt)
        # Convertir a lista de diccionarios para el DTO
        return [dict(row._mapping) for row in result.fetchall()]

    async def get_kardex_history(
        self,
        id_producto: Optional[int] = None,
        tipo_movimiento: Optional[str] = None,
        skip: int = 0,
        limit: int = 50
    ):
        query = """
            SELECT 
                m.id_movimiento,
                p.nombre AS producto,
                m.tipo_movimiento,
                m.cantidad,
                m.stock_anterior,
                m.stock_nuevo,
                u.username AS usuario,
                m.observacion,
                m.fecha
            FROM inventory.movimientos_kardex m
            JOIN inventory.productos p ON m.id_producto = p.id_producto
            JOIN auth.usuarios u ON m.id_usuario = u.id_usuario
        """
        conditions = []
        params = {
            "p_skip": skip,
            "p_limit": limit
        }

        if id_producto is not None:
            conditions.append("m.id_producto = :p_id_producto")
            params["p_id_producto"] = id_producto

        if tipo_movimiento is not None:
            conditions.append("CAST(m.tipo_movimiento AS TEXT) = :p_tipo_movimiento")
            params["p_tipo_movimiento"] = tipo_movimiento

        if conditions:
            query += " WHERE " + " AND ".join(conditions)

        query += " ORDER BY m.fecha DESC, m.id_movimiento DESC LIMIT :p_limit OFFSET :p_skip"

        result = await self.session.execute(text(query), params)
        return [dict(row._mapping) for row in result.fetchall()]

    async def search_productos(
        self,
        skip: int = 0,
        limit: int = 50,
        search: Optional[str] = None,
        include_inactive: bool = False
    ):
        stmt = select(ProductoModel).options(joinedload(ProductoModel.categoria))

        if not include_inactive:
            stmt = stmt.where(ProductoModel.estado == True)

        if search:
            term = f"%{search.strip()}%"
            stmt = stmt.where(
                (ProductoModel.nombre.ilike(term)) |
                (ProductoModel.codigo_barras.ilike(term))
            )

        stmt = stmt.order_by(ProductoModel.id_producto.asc()).offset(skip).limit(limit)
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_by_id(self, id_producto: int) -> Optional[ProductoModel]:
        stmt = (
            select(ProductoModel)
            .options(joinedload(ProductoModel.categoria))
            .where(ProductoModel.id_producto == id_producto)
        )
        result = await self.session.execute(stmt)
        return result.scalars().first()

    async def get_by_id_for_update(self, id_producto: int) -> Optional[ProductoModel]:
        stmt = (
            select(ProductoModel)
            .options(noload(ProductoModel.categoria))
            .where(ProductoModel.id_producto == id_producto)
            .with_for_update(of=ProductoModel)
        )
        result = await self.session.execute(stmt)
        return result.scalars().first()

    async def check_barcode_exists(
        self,
        codigo_barras: str,
        exclude_id: Optional[int] = None
    ) -> bool:
        stmt = select(ProductoModel.id_producto).where(
            ProductoModel.codigo_barras == codigo_barras
        )
        if exclude_id is not None:
            stmt = stmt.where(ProductoModel.id_producto != exclude_id)

        result = await self.session.execute(stmt)
        return result.scalars().first() is not None

    async def get_categoria_by_id(self, id_categoria: int) -> Optional[CategoriaModel]:
        return await self.session.get(CategoriaModel, id_categoria)

    async def insert_kardex_movement(
        self,
        id_producto: int,
        id_usuario: int,
        tipo_movimiento: str,
        cantidad: int,
        stock_anterior: int,
        stock_nuevo: int,
        observacion: str
    ) -> int:
        stmt = text("""
            INSERT INTO inventory.movimientos_kardex (
                id_producto,
                id_usuario,
                tipo_movimiento,
                cantidad,
                stock_anterior,
                stock_nuevo,
                observacion
            )
            VALUES (
                :p_id_producto,
                :p_id_usuario,
                :p_tipo_movimiento,
                :p_cantidad,
                :p_stock_anterior,
                :p_stock_nuevo,
                :p_observacion
            )
            RETURNING id_movimiento
        """)

        result = await self.session.execute(stmt, {
            "p_id_producto": id_producto,
            "p_id_usuario": id_usuario,
            "p_tipo_movimiento": tipo_movimiento,
            "p_cantidad": cantidad,
            "p_stock_anterior": stock_anterior,
            "p_stock_nuevo": stock_nuevo,
            "p_observacion": observacion
        })
        return result.scalar()

class CategoriaRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_id(self, id_categoria: int) -> Optional[CategoriaModel]:
        return await self.session.get(CategoriaModel, id_categoria)

    async def check_name_exists(self, nombre: str) -> bool:
        # Busca ignorando mayúsculas/minúsculas para evitar duplicados como 'Laptops' y 'laptops'
        stmt = select(CategoriaModel.id_categoria).where(CategoriaModel.nombre.ilike(nombre))
        result = await self.session.execute(stmt)
        return result.scalars().first() is not None

    async def get_all(self, skip: int, limit: int, include_inactive: bool = False):
        stmt = select(CategoriaModel)
        if not include_inactive:
            stmt = stmt.where(CategoriaModel.estado == True)
        
        stmt = stmt.offset(skip).limit(limit).order_by(CategoriaModel.nombre)
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def create(self, categoria: CategoriaModel) -> CategoriaModel:
        self.session.add(categoria)
        await self.session.flush()
        await self.session.refresh(categoria)
        return categoria