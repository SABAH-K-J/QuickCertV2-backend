from sqlalchemy import Column, Integer, String
from sqlalchemy.orm import relationship
from app.databases.connection import Base


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, nullable=False)
    password_hash = Column(String, nullable=True) # nullable for OAuth
    google_id = Column(String, unique=True, nullable=True)

    templates = relationship(
        "Template",
        back_populates="user",
        cascade="all, delete"
    )

    generated_certificates = relationship(
        "GeneratedCertificate",
        back_populates="user",
        cascade="all, delete"
    )