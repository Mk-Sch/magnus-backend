# app/modules/dashboard/infrastructure/repository.py
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text

class DashboardRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_general_metrics(self) -> dict:
        stmt = text("""
            SELECT 
                COALESCE((SELECT SUM(total) FROM pos.ventas WHERE fecha_venta::date = CURRENT_DATE AND estado = 'COMPLETADA'), 0) AS ventas_hoy,
                (SELECT COUNT(id_venta) FROM pos.ventas WHERE fecha_venta::date = CURRENT_DATE AND estado = 'COMPLETADA') AS operaciones_hoy,
                COALESCE((SELECT SUM(stock_actual * precio_compra) FROM inventory.productos WHERE estado = true), 0) AS valorizacion_almacen
        """)
        result = await self.session.execute(stmt)
        row = result.fetchone()
        
        return {
            "ventas_totales_hoy": row._mapping["ventas_hoy"],
            "cantidad_operaciones_hoy": row._mapping["operaciones_hoy"],
            "valorizacion_total_almacen": row._mapping["valorizacion_almacen"]
        }