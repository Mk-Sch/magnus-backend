import json
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from sqlalchemy.exc import DatabaseError
from app.modules.pos.presentation.schemas import VentaCreateDTO

class PosRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def ejecutar_sp_venta(self, id_usuario: int, request: VentaCreateDTO) -> int:
        # Pydantic v2: model_dump(mode='json') convierte Decimal a float/string compatible con JSON
        items_dict = [item.model_dump(mode='json') for item in request.items]
        items_json_str = json.dumps(items_dict)
        
        stmt = text("""
            SELECT pos.fn_registrar_venta(
                :p_id_usuario, 
                :p_id_cliente, 
                CAST(:p_tipo_comprobante AS pos.tipo_comprobante_enum), 
                :p_serie, 
                :p_numero, 
                CAST(:p_items AS jsonb)
            )
        """)
        
        params = {
            "p_id_usuario": id_usuario,
            "p_id_cliente": request.id_cliente,
            "p_tipo_comprobante": request.tipo_comprobante,
            "p_serie": request.serie,
            "p_numero": request.numero,
            "p_items": items_json_str
        }

        try:
            result = await self.session.execute(stmt, params)
            # Retorna el ID de la venta generado por el SP
            return result.scalar()
        except DatabaseError as e:
            # Capturar excepciones lanzadas por 'RAISE EXCEPTION' en PL/pgSQL
            error_msg = str(e.orig)
            raise ValueError(error_msg)