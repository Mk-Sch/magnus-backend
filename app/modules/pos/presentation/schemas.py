from pydantic import BaseModel, Field
from decimal import Decimal
from typing import List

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