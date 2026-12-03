import json
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text, select, or_
from sqlalchemy.exc import DatabaseError, IntegrityError
from app.modules.pos.presentation.schemas import VentaCreateDTO
from typing import List, Optional
from app.modules.pos.infrastructure.models import ClienteModel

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

class ClienteRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_id(self, id_cliente: int) -> Optional[ClienteModel]:
        return await self.session.get(ClienteModel, id_cliente)

    async def check_documento_exists(
        self,
        tipo_documento: str,
        numero_documento: str,
        exclude_id: Optional[int] = None
    ) -> bool:
        stmt = select(ClienteModel.id_cliente).where(
            ClienteModel.tipo_documento == tipo_documento,
            ClienteModel.numero_documento == numero_documento
        )
        if exclude_id is not None:
            stmt = stmt.where(ClienteModel.id_cliente != exclude_id)

        result = await self.session.execute(stmt)
        return result.scalars().first() is not None

    async def search(
        self,
        skip: int = 0,
        limit: int = 50,
        search_term: Optional[str] = None,
        tipo_documento: Optional[str] = None
    ) -> List[ClienteModel]:
        stmt = select(ClienteModel)

        if tipo_documento:
            stmt = stmt.where(ClienteModel.tipo_documento == tipo_documento)

        if search_term:
            term = f"%{search_term.strip()}%"
            stmt = stmt.where(
                or_(
                    ClienteModel.numero_documento.ilike(term),
                    ClienteModel.nombre_razon_social.ilike(term)
                )
            )

        stmt = stmt.order_by(ClienteModel.id_cliente.asc()).offset(skip).limit(limit)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def create(self, cliente: ClienteModel) -> ClienteModel:
        self.session.add(cliente)
        await self.session.flush()
        await self.session.refresh(cliente)
        return cliente

    async def delete(self, cliente: ClienteModel) -> None:
        await self.session.delete(cliente)
        await self.session.flush()