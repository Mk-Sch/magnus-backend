from pydantic import BaseModel, Field, ConfigDict
from decimal import Decimal
from typing import Optional, List

class ProductoCreateDTO(BaseModel):
    codigo_barras: str = Field(..., max_length=50, description="Código único de escaneo")
    nombre: str = Field(..., max_length=120)
    id_categoria: int = Field(..., gt=0)
    precio_venta: Decimal = Field(..., gt=0, max_digits=12, decimal_places=2)
    precio_compra: Decimal = Field(..., ge=0, max_digits=12, decimal_places=2)
    stock_actual: int = Field(..., ge=0)
    stock_minimo: int = Field(default=5, ge=0)

class ProductoResponseDTO(ProductoCreateDTO):
    id_producto: int
    estado: bool
    nombre_categoria: Optional[str] = None
    
    model_config = ConfigDict(from_attributes=True)

class AlertaStockDTO(BaseModel):
    id_producto: int
    codigo_barras: str
    producto: str
    categoria: str
    stock_actual: int
    stock_minimo: int
    deficit_stock: int
    nivel_alerta: str