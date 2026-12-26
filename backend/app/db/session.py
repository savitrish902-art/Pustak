from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from app.core.config import settings


def database_url_with_driver(url: str) -> str:
    # SQLAlchemy's default PostgreSQL driver can vary by version.
    if url.startswith("postgresql://"):
        return url.replace("postgresql://", "postgresql+psycopg2://", 1)
    return url


# If using SQLite, set check_same_thread=False (required for FastAPI multi-threading).
# If using PostgreSQL, connect_args is empty.
connect_args = {"check_same_thread": False} if settings.DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(
    database_url_with_driver(settings.DATABASE_URL),
    connect_args=connect_args,
    echo=False  # Set to True if you want to print every SQL statement in the console
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base class for all SQLAlchemy models to inherit from
Base = declarative_base()


def get_db():
    """
    FastAPI dependency that yields a database session per request
    and ensures it is properly closed when the request is done.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
