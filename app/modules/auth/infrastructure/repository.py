# app/modules/auth/infrastructure/repository.py
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.modules.auth.infrastructure.models import UsuarioModel

class AuthRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_user_by_username_or_email(self, identifier: str) -> Optional[UsuarioModel]:
        """Busca un usuario por su username o email haciendo un Join con su Rol."""
        stmt = select(UsuarioModel).where(
            (UsuarioModel.username == identifier) | (UsuarioModel.email == identifier)
        )
        result = await self.session.execute(stmt)
        return result.scalars().first()