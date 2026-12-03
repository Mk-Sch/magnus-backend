from datetime import datetime
from enum import Enum
from pydantic import BaseModel, ConfigDict, model_validator, Field
from decimal import Decimal
from typing import List, Optional

class ItemVentaDTO(BaseModel):
    id_producto: int = Field(..., gt=0, description="ID del producto en catálogo")
    cantidad: int = Field(..., gt=0, description="Unidades a vender")
    precio_unitario: Decimal = Field(..., gt=0, max_digits=12, decimal_places=2)

class VentaCreateDTO(BaseModel):
    # Por defecto asume 1 ("CLIENTE VARIOS" insertado en la semilla SQL)
    id_cliente: int = Field(default=1, gt=0) 
    tipo_comprobante: str = Field(..., pattern="^(BOLETA|FACTURA|TICKET)$")
    serie: str = Field(..., min_length=3, max_length=10)
    numero: str = Field(..., min_length=1, max_length=10)
    items: List[ItemVentaDTO] = Field(..., min_length=1, description="Debe contener al menos 1 producto")

class VentaResponseDTO(BaseModel):
    id_venta: int
    mensaje: str = "Transacción comercial registrada con éxito"

class TipoDocumentoEnum(str, Enum):
    DNI = "DNI"
    RUC = "RUC"
    CE = "CE"
    PASAPORTE = "PASAPORTE"
    VARIOS = "VARIOS"


class ClienteCreateDTO(BaseModel):
    tipo_documento: TipoDocumentoEnum
    numero_documento: str = Field(..., min_length=4, max_length=15, description="DNI (8 dígitos), RUC (11 dígitos), CE o Pasaporte")
    nombre_razon_social: str = Field(..., min_length=2, max_length=150)
    telefono: Optional[str] = Field(None, max_length=20)
    email: Optional[str] = Field(
        None,
        max_length=100,
        pattern=r"^[\w\.-]+@[\w\.-]+\.\w+$",
        description="Correo electrónico válido"
    )

    @model_validator(mode="after")
    def validar_formato_documento(self) -> "ClienteCreateDTO":
        doc = self.numero_documento.strip()
        self.numero_documento = doc

        if self.tipo_documento == TipoDocumentoEnum.DNI and (not doc.isdigit() or len(doc) != 8):
            raise ValueError("El DNI debe contener exactamente 8 dígitos numéricos.")
        if self.tipo_documento == TipoDocumentoEnum.RUC and (not doc.isdigit() or len(doc) != 11):
            raise ValueError("El RUC debe contener exactamente 11 dígitos numéricos.")
        return self


class ClienteUpdateDTO(BaseModel):
    tipo_documento: Optional[TipoDocumentoEnum] = None
    numero_documento: Optional[str] = Field(None, min_length=4, max_length=15)
    nombre_razon_social: Optional[str] = Field(None, min_length=2, max_length=150)
    telefono: Optional[str] = Field(None, max_length=20)
    email: Optional[str] = Field(
        None,
        max_length=100,
        pattern=r"^[\w\.-]+@[\w\.-]+\.\w+$"
    )


class ClienteResponseDTO(BaseModel):
    id_cliente: int
    tipo_documento: TipoDocumentoEnum
    numero_documento: str
    nombre_razon_social: str
    telefono: Optional[str] = None
    email: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)