"""
user_model.py
-------------
Database table model for user accounts (`users` table).

Each user owns their own private templates and certificate generation history.
Deleting a user automatically deletes their templates and history rows
(`cascade="all, delete"`).
"""

from sqlalchemy import Column, Integer, String
from sqlalchemy.orm import relationship
from app.databases.connection import Base


class User(Base):
    __tablename__ = "users"

    # Unique auto-incrementing user ID
    id = Column(Integer, primary_key=True)
    # Display name shown in the dashboard greeting
    name = Column(String, nullable=False)
    # Unique login email address
    email = Column(String, unique=True, nullable=False)
    # Bcrypt-hashed password (never store plain-text passwords).
    # Nullable so future OAuth accounts (e.g. Google login) don't need one.
    password_hash = Column(String, nullable=True)
    # Reserved for optional Google OAuth sign-in
    google_id = Column(String, unique=True, nullable=True)

    # One-to-many: a user can own many templates
    templates = relationship(
        "Template",
        back_populates="user",
        cascade="all, delete"
    )

    # One-to-many: a user can have many generated certificate history records
    generated_certificates = relationship(
        "GeneratedCertificate",
        back_populates="user",
        cascade="all, delete"
    )