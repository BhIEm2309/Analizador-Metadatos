from sqlalchemy import create_engine, Column, Integer, String, DateTime
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import datetime

# Creamos el archivo de la base de datos
SQLALCHEMY_DATABASE_URL = "sqlite:///./metadata_stats.db"

engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Definimos la tabla de estadísticas (KPIs)
class FileStat(Base):
    __tablename__ = "file_stats"
    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String)
    file_type = Column(String) # MIME type (ej: image/jpeg)
    size_kb = Column(Integer)
    is_valid = Column(String)  # "True" o "False"
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

# Crea las tablas físicamente
Base.metadata.create_all(bind=engine)