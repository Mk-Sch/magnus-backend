# app/modules/dashboard/presentation/routers.py
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db_session
from app.core.security import RoleChecker

from app.modules.dashboard.presentation.schemas import DashboardMetricsDTO
from app.modules.dashboard.infrastructure.repository import DashboardRepository

router = APIRouter(prefix="/dashboard", tags=["Analíticas y Reportes"])

@router.get(
    "/metrics", 
    response_model=DashboardMetricsDTO,
    dependencies=[Depends(RoleChecker(["ADMINISTRADOR"]))] # Solo nivel Ejecutivo
)
async def get_dashboard_metrics(session: AsyncSession = Depends(get_db_session)):
    repo = DashboardRepository(session)
    metrics = await repo.get_general_metrics()
    return DashboardMetricsDTO(**metrics)