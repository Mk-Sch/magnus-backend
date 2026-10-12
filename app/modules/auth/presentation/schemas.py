# app/modules/auth/presentation/schemas.py
from pydantic import BaseModel, EmailStr, Field

class LoginRequestDTO(BaseModel):
    # Permite iniciar sesión tanto con email como con el username
    identifier: str = Field(..., min_length=3, max_length=100, description="Username o Email")
    password: str = Field(..., min_length=6, description="Contraseña en texto plano")

class TokenResponseDTO(BaseModel):
    access_token: str
    token_type: str = "bearer"