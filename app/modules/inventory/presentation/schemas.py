from pydantic import BaseModel, Field, ConfigDict
from decimal import Decimal
from typing import Optional, List
from datetime import datetime
from enum import Enum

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

class TipoMovimientoEnum(str, Enum):
    INGRESO_COMPRA = "INGRESO_COMPRA"
    SALIDA_VENTA = "SALIDA_VENTA"
    AJUSTE_POSITIVO = "AJUSTE_POSITIVO"
    AJUSTE_NEGATIVO = "AJUSTE_NEGATIVO"
    DEVOLUCION = "DEVOLUCION"

class MovimientoKardexDTO(BaseModel):
    id_movimiento: int
    producto: str
    tipo_movimiento: str
    cantidad: int
    stock_anterior: int
    stock_nuevo: int
    usuario: str
    observacion: Optional[str] = None
    fecha: datetime

class CategoriaCreateDTO(BaseModel):
    nombre: str = Field(..., min_length=2, max_length=50, description="Nombre único de la categoría")
    descripcion: Optional[str] = Field(None, max_length=150)

class CategoriaUpdateDTO(BaseModel):
    # Usamos Optional porque en un PATCH/PUT el usuario podría querer actualizar solo la descripción
    nombre: Optional[str] = Field(None, min_length=2, max_length=50)
    descripcion: Optional[str] = Field(None, max_length=150)

class CategoriaResponseDTO(BaseModel):
    id_categoria: int
    nombre: str
    descripcion: Optional[str] = None
    estado: bool
    
    model_config = ConfigDict(from_attributes=True)