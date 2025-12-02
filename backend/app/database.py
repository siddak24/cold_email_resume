# backend/app/database.py
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from .config import settings
import os

# Dev-first: use SQLite by default so you can run the backend without Docker.
# To use MySQL later, set USE_SQLITE=0 in your environment (or .env).
USE_SQLITE = os.getenv("USE_SQLITE", "1") == "1"

if USE_SQLITE:
    DATABASE_URL = "sqlite:///./dev.db"
    # SQLite needs check_same_thread disabled for SQLAlchemy sync usage in FastAPI dev
    engine = create_engine(
        DATABASE_URL,
        echo=False,
        future=True,
        connect_args={"check_same_thread": False},
    )
else:
    # Note: mysql+mysqlconnector requires mysql-connector-python package
    DATABASE_URL = (
        f"mysql+mysqlconnector://{settings.database_user}:{settings.database_password}"
        f"@{settings.database_host}:{settings.database_port}/{settings.database_name}"
    )
    engine = create_engine(DATABASE_URL, echo=False, future=True)

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()


# Dependency for FastAPI routes
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
