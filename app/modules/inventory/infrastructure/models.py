from sqlalchemy import Column, Integer, String, BigInteger, Numeric, Boolean, ForeignKey
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()

class CategoriaModel(Base):
    __tablename__ = "categorias"
    __table_args__ = {"schema": "inventory"}
    
    id_categoria = Column(Integer, primary_key=True)
    nombre = Column(String(50), unique=True, nullable=False)
    estado = Column(Boolean, default=True)

class ProductoModel(Base):
    __tablename__ = "productos"
    __table_args__ = {"schema": "inventory"}
    
    id_producto = Column(BigInteger, primary_key=True)
    codigo_barras = Column(String(50), unique=True, nullable=False)
    nombre = Column(String(120), nullable=False)
    id_categoria = Column(Integer, ForeignKey("inventory.categorias.id_categoria"), nullable=False)
    precio_venta = Column(Numeric(12, 2), nullable=False)
    precio_compra = Column(Numeric(12, 2), nullable=False)
    stock_actual = Column(Integer, nullable=False)
    stock_minimo = Column(Integer, default=5, nullable=False)
    estado = Column(Boolean, default=True)
    
    # Relación
    categoria = relationship("CategoriaModel", lazy="joined")