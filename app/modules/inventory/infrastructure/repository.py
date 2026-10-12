from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, text
from app.modules.inventory.infrastructure.models import ProductoModel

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