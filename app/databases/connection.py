"""
connection.py
-------------
Database setup using SQLAlchemy.

This file creates:
  - `engine`: connects Python to SQLite (local dev) or PostgreSQL (production).
  - `SessionLocal`: a factory that creates one database session per HTTP request.
  - `Base`: the parent class that all database table models inherit from.
  - `get_db()`: a FastAPI dependency that opens a session, gives it to a route,
    and automatically closes it when the request finishes.
"""

import os
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

load_dotenv()

# Example local value: "sqlite:///./certify.db"
# Example prod value:  "postgresql://user:pass@host/dbname"
DATABASE_URL = os.getenv("DATABASE_URL")

# SQLite doesn't support the standard connection pool settings used by PostgreSQL.
if DATABASE_URL.startswith("sqlite"):
    engine = create_engine(
        DATABASE_URL,
        # Allow FastAPI's worker threads to share the SQLite connection safely
        connect_args={"check_same_thread": False},
    )
else:
    # PostgreSQL production settings: reuse connections and recover from dropped ones
    engine = create_engine(
        DATABASE_URL,
        pool_size=5,         # Number of connections kept open in the pool
        max_overflow=10,     # Extra temporary connections allowed during traffic spikes
        pool_pre_ping=True,  # Test connections before use to detect stale/closed ones
        pool_recycle=300,    # Recycle connections every 5 minutes
    )

# Each call to SessionLocal() creates a fresh DB session.
# autocommit=False means we explicitly call db.commit() to save changes.
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

# All SQLAlchemy ORM model classes (User, Template, etc.) inherit from Base
Base = declarative_base()


def get_db():
    """
    FastAPI dependency that provides a database session for a single request.
    Using `yield` ensures the `finally` block always closes the connection,
    even if the route raises an error.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
