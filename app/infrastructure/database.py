import os
import logging
from pathlib import Path
from typing import Generator

from sqlalchemy import Column, Integer, MetaData, String, Table, Text, create_engine, event, select
from sqlalchemy.engine import Engine
from sqlalchemy.pool import QueuePool, StaticPool

logger = logging.getLogger(__name__)

# Detectar entorno (Docker vs local)
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./data/app.db")

# Configuración de engine según tipo de BD
_engine_kwargs = {"future": True}

if DATABASE_URL.startswith("sqlite"):
    # SQLite local
    Path("data").mkdir(parents=True, exist_ok=True)
    _engine_kwargs["connect_args"] = {"check_same_thread": False}
    _engine_kwargs["poolclass"] = StaticPool
elif DATABASE_URL.startswith("postgresql"):
    # PostgreSQL con pool de conexiones
    _engine_kwargs["poolclass"] = QueuePool
    _engine_kwargs["pool_size"] = 5
    _engine_kwargs["max_overflow"] = 10
    _engine_kwargs["pool_pre_ping"] = True  # Validar conexiones antes de usarlas

engine: Engine = create_engine(DATABASE_URL, **_engine_kwargs)

# Para SQLite, habilitar foreign keys
@event.listens_for(Engine, "connect")
def set_sqlite_pragma(dbapi_conn, connection_record):
    if "sqlite" in str(dbapi_conn):
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

metadata = MetaData()

analysis_jobs = Table(
    "analysis_jobs",
    metadata,
    Column("job_id", String(36), primary_key=True),
    Column("status", String(32), nullable=False),
    Column("result_json", Text, nullable=True),
    Column("error", Text, nullable=True),
)

analysis_metrics = Table(
    "analysis_metrics",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("total_scans", Integer, nullable=False, default=0),
    Column("virus_detected_total", Integer, nullable=False, default=0),
)


def initialize_database() -> None:
    """Inicializar la base de datos con reintentos para Docker."""
    max_retries = 10
    retry_count = 0
    
    while retry_count < max_retries:
        try:
            metadata.create_all(engine)
            logger.info("Base de datos inicializada correctamente")
            
            # Verificar e inicializar métricas
            with engine.begin() as connection:
                existing_row = connection.execute(
                    select(analysis_metrics.c.id).where(analysis_metrics.c.id == 1)
                ).first()
                
                if existing_row is None:
                    connection.execute(
                        analysis_metrics.insert().values(
                            id=1,
                            total_scans=0,
                            virus_detected_total=0,
                        )
                    )
                    logger.info("Métricas inicializadas")
            return
            
        except Exception as exc:
            retry_count += 1
            logger.warning(f"Error inicializando BD (intento {retry_count}/{max_retries}): {exc}")
            
            if retry_count >= max_retries:
                logger.error(f"No se pudo conectar a la BD después de {max_retries} intentos")
                raise
            
            import time
            time.sleep(1)


def get_connection():
    """Obtener una conexión a la base de datos."""
    return engine.connect()


def get_session():
    """Generador de sesiones SQLAlchemy (para uso futuro con ORM)."""
    from sqlalchemy.orm import sessionmaker
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
