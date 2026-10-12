# app/modules/auth/application/service.py
from fastapi import HTTPException, status
from app.modules.auth.infrastructure.repository import AuthRepository
from app.core.security import verify_password, create_access_token

class AuthService:
    def __init__(self, repository: AuthRepository):
        self.repository = repository

    async def authenticate_user(self, identifier: str, password: str) -> str:
        # 1. Buscar usuario
        user = await self.repository.get_user_by_username_or_email(identifier)
        
        # 2. Validar existencia y credenciales de forma agnóstica para evitar user enumeration
        if not user or not verify_password(password, user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Credenciales incorrectas",
                headers={"WWW-Authenticate": "Bearer"},
            )
            
        # 3. Validar estado (Regla de negocio: Solo usuarios ACTIVOS pueden operar)
        if user.estado != "ACTIVO":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="El usuario se encuentra inactivo o bloqueado. Contacte al administrador."
            )

        # 4. Generar payload del JWT (Claims)
        jwt_payload = {
            "sub": str(user.id_usuario),
            "username": user.username,
            "rol": user.rol.nombre
        }
        
        return create_access_token(data=jwt_payload)