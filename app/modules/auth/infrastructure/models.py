# app/modules/auth/infrastructure/models.py
from sqlalchemy import Column, Integer, String, BigInteger, ForeignKey, Enum
from sqlalchemy.orm import relationship, declarative_base

Base = declarative_base()

class RolModel(Base):
    __tablename__ = "roles"
    __table_args__ = {"schema": "auth"}
    
    id_rol = Column(Integer, primary_key=True)
    nombre = Column(String(30), unique=True, nullable=False)
    descripcion = Column(String(150))

class UsuarioModel(Base):
    __tablename__ = "usuarios"
    __table_args__ = {"schema": "auth"}
    
    id_usuario = Column(BigInteger, primary_key=True)
    id_rol = Column(Integer, ForeignKey("auth.roles.id_rol"))
    username = Column(String(50), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    email = Column(String(100), unique=True, nullable=False)
    estado = Column(String, default="ACTIVO", nullable=False) # Mapeo simplificado del Enum
    
    # Carga de la relación (Lazy Load o Eager Load según el repositorio)
    rol = relationship("RolModel", lazy="joined")