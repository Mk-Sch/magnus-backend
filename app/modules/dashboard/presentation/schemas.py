# app/modules/dashboard/presentation/schemas.py
from pydantic import BaseModel
from decimal import Decimal

class DashboardMetricsDTO(BaseModel):
    ventas_totales_hoy: Decimal
    cantidad_operaciones_hoy: int
    valorizacion_total_almacen: Decimal