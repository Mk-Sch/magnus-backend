# app/modules/pos/infrastructure/models.py
from sqlalchemy import Column, BigInteger, String, DateTime, func
from sqlalchemy.dialects.postgresql import ENUM
from sqlalchemy.orm import declarative_base

Base = declarative_base()

tipo_documento_pg_enum = ENUM(
    "DNI", "RUC", "CE", "PASAPORTE", "VARIOS",
    name="tipo_documento_enum",
    schema="pos",
    create_type=False
)


class ClienteModel(Base):
    __tablename__ = "clientes"
    __table_args__ = {"schema": "pos"}

    id_cliente = Column(BigInteger, primary_key=True, autoincrement=True)
    tipo_documento = Column(tipo_documento_pg_enum, nullable=False)
    numero_documento = Column(String(15), nullable=False)
    nombre_razon_social = Column(String(150), nullable=False)
    telefono = Column(String(20), nullable=True)
    email = Column(String(100), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )