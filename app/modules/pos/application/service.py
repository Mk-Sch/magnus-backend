from fastapi import HTTPException, status
from app.modules.pos.infrastructure.repository import PosRepository
from app.modules.pos.presentation.schemas import VentaCreateDTO

class VentaService:
    def __init__(self, repository: PosRepository):
        self.repository = repository

    async def registrar_venta(self, id_usuario: int, request: VentaCreateDTO) -> int:
        try:
            id_venta = await self.repository.ejecutar_sp_venta(id_usuario, request)
            return id_venta
        except ValueError as ve:
            # Errores de negocio controlados desde la BD (Ej: Stock insuficiente)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Error en la regla de negocio: {str(ve)}"
            )
        except Exception as e:
            # Fallos imprevistos de base de datos
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Error crítico al procesar la transacción POS."
            )