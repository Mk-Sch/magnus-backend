# app/modules/auth/application/service.py
from fastapi import HTTPException, status
from app.modules.auth.infrastructure.repository import AuthRepository
from app.core.security import verify_password, create_access_token, create_refresh_token
from app.core.config import settings
import jwt
from app.modules.auth.infrastructure.models import UsuarioModel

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

        access_token = create_access_token(data=jwt_payload)
        refresh_token = create_refresh_token(data={"sub": str(user.id_usuario)}) # Solo guarda el ID
        
        return access_token, refresh_token

    async def refresh_access_token(self, refresh_token: str) -> tuple[str, str]:
        try:
            # 1. Validar firma y expiración del refresh_token
            payload = jwt.decode(
                refresh_token, 
                settings.SECRET_KEY.get_secret_value(), 
                algorithms=[settings.ALGORITHM]
            )
            
            # 2. Asegurarnos que no nos estén enviando un access_token normal
            if payload.get("type") != "refresh":
                raise HTTPException(status_code=401, detail="Token inválido para esta operación")
                
            user_id = int(payload.get("sub"))
            
        except jwt.ExpiredSignatureError:
            raise HTTPException(status_code=401, detail="Refresh token ha expirado. Inicie sesión nuevamente.")
        except jwt.PyJWTError:
            raise HTTPException(status_code=401, detail="Refresh token inválido.")

        # 3. Validar en BD que el usuario siga existiendo y esté ACTIVO
        # (Reutilizamos un método del repositorio, asumiendo que tienes un get_user_by_id)
        user = await self.repository.session.get(UsuarioModel, user_id)
        if not user or user.estado != "ACTIVO":
            raise HTTPException(status_code=403, detail="Usuario inactivo o no encontrado")

        # 4. Generar el nuevo par de tokens
        jwt_payload = {
            "sub": str(user.id_usuario),
            "username": user.username,
            "rol": user.rol.nombre
        }
        
        new_access_token = create_access_token(data=jwt_payload)
        new_refresh_token = create_refresh_token(data={"sub": str(user.id_usuario)})
        
        return new_access_token, new_refresh_token