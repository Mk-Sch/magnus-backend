from fastapi import HTTPException, status
from app.modules.pos.infrastructure.repository import PosRepository, ClienteRepository
from app.modules.pos.presentation.schemas import VentaCreateDTO, ClienteCreateDTO, ClienteUpdateDTO, TipoDocumentoEnum
from typing import List, Optional
from sqlalchemy.exc import IntegrityError
from app.modules.pos.infrastructure.models import ClienteModel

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

class ClienteService:
    def __init__(self, repository: ClienteRepository):
        self.repository = repository

    @staticmethod
    def _validar_documento(tipo: str, numero: str) -> None:
        if tipo == TipoDocumentoEnum.DNI.value and (not numero.isdigit() or len(numero) != 8):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="El DNI debe contener exactamente 8 dígitos numéricos."
            )
        if tipo == TipoDocumentoEnum.RUC.value and (not numero.isdigit() or len(numero) != 11):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="El RUC debe contener exactamente 11 dígitos numéricos."
            )

    async def create_cliente(self, dto: ClienteCreateDTO) -> ClienteModel:
        exists = await self.repository.check_documento_exists(
            dto.tipo_documento.value, dto.numero_documento
        )
        if exists:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Ya existe un cliente registrado con {dto.tipo_documento.value} '{dto.numero_documento}'."
            )

        nuevo_cliente = ClienteModel(
            tipo_documento=dto.tipo_documento.value,
            numero_documento=dto.numero_documento.strip(),
            nombre_razon_social=dto.nombre_razon_social.strip(),
            telefono=dto.telefono.strip() if dto.telefono else None,
            email=dto.email.strip().lower() if dto.email else None
        )
        return await self.repository.create(nuevo_cliente)

    async def get_cliente(self, id_cliente: int) -> ClienteModel:
        cliente = await self.repository.get_by_id(id_cliente)
        if not cliente:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Cliente con ID {id_cliente} no encontrado."
            )
        return cliente

    async def list_clientes(
        self,
        skip: int,
        limit: int,
        search: Optional[str] = None,
        tipo_documento: Optional[TipoDocumentoEnum] = None
    ) -> List[ClienteModel]:
        tipo_val = tipo_documento.value if tipo_documento else None
        return await self.repository.search(skip, limit, search, tipo_val)

    async def update_cliente(self, id_cliente: int, dto: ClienteUpdateDTO) -> ClienteModel:
        cliente = await self.get_cliente(id_cliente)

        # Proteger el documento del cliente genérico de mostrador (ID 1)
        if id_cliente == 1 and (dto.tipo_documento is not None or dto.numero_documento is not None):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No se puede modificar el documento del cliente genérico del sistema (CLIENTE VARIOS)."
            )

        nuevo_tipo = dto.tipo_documento.value if dto.tipo_documento else cliente.tipo_documento
        nuevo_numero = dto.numero_documento.strip() if dto.numero_documento else cliente.numero_documento

        # Validar consistencia cruzada si se actualizó tipo o número de documento
        if dto.tipo_documento is not None or dto.numero_documento is not None:
            self._validar_documento(nuevo_tipo, nuevo_numero)
            if await self.repository.check_documento_exists(nuevo_tipo, nuevo_numero, exclude_id=id_cliente):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Otro cliente ya usa {nuevo_tipo} '{nuevo_numero}'."
                )
            cliente.tipo_documento = nuevo_tipo
            cliente.numero_documento = nuevo_numero

        if dto.nombre_razon_social is not None:
            cliente.nombre_razon_social = dto.nombre_razon_social.strip()
        if dto.telefono is not None:
            cliente.telefono = dto.telefono.strip()
        if dto.email is not None:
            cliente.email = dto.email.strip().lower()

        return cliente

    async def delete_cliente(self, id_cliente: int) -> None:
        if id_cliente == 1:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No se puede eliminar el cliente genérico del sistema (CLIENTE VARIOS)."
            )

        cliente = await self.get_cliente(id_cliente)
        try:
            await self.repository.delete(cliente)
        except IntegrityError:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="No se puede eliminar el cliente porque posee ventas registradas en el sistema."
            )