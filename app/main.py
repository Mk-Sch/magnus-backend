from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.modules.auth.presentation.routers import router as auth_router
from app.modules.inventory.presentation.routers import router as inventory_router
from app.modules.pos.presentation.routers import router as pos_router
from app.modules.dashboard.presentation.routers import router as dashboard_router

def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.PROJECT_NAME,
        version=settings.VERSION,
        description="API RESTful para Sistema de Gestión de Ventas e Inventarios",
        docs_url="/docs",
        redoc_url="/redoc"
    )

    # Configuración estricta de CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
        "https://magnus-frontend-amber.vercel.app",
        "http://localhost:5173",
        "http://localhost:3000",
        ],
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["*"],
    )

    # Aquí registraremos los routers más adelante
    # from app.modules.pos.presentation.routers import router as pos_router
    app.include_router(auth_router, prefix=settings.API_V1_STR)
    app.include_router(inventory_router, prefix=settings.API_V1_STR)
    app.include_router(pos_router, prefix=settings.API_V1_STR)
    app.include_router(dashboard_router, prefix=settings.API_V1_STR)

    @app.get("/health", tags=["System"])
    async def health_check():
        return {"status": "ok", "version": settings.VERSION}

    return app

app = create_app()