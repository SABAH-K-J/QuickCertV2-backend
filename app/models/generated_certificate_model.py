"""
generated_certificate_model.py
-------------------------------
SQLAlchemy model for persisting every certificate generation event.

Each row records:
  - which user triggered the generation
  - which template was used (nullable FK — template can be deleted without
    losing history, because template_name is denormalized)
  - a human-readable recipient label (e.g. the {name} value, or "42 recipients")
  - the file path of the output PNG or ZIP
  - when it was generated
  - whether it was a single or bulk generation

Design decisions:
  - template_name is stored redundantly so history rows remain readable even
    after the source template is deleted.
  - file_path stores the relative path that FastAPI's /generated static mount
    serves, so the frontend can construct a direct download URL.
"""

from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from app.databases.connection import Base


class GeneratedCertificate(Base):
    __tablename__ = "generated_certificates"

    id = Column(Integer, primary_key=True)

    # Owner — required; cascade deletes history when user is removed
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    # Source template — nullable so deleting a template doesn't break history
    template_id = Column(Integer, ForeignKey("templates.id"), nullable=True)

    # Denormalized name — stays readable after template deletion
    template_name = Column(String, nullable=False)

    # Human-readable label: the {name} value for single, "N recipients" for bulk
    recipient = Column(String, nullable=True)

    # Relative path served by FastAPI's /generated static mount
    file_path = Column(String, nullable=False)

    # QR verification token (uuid)
    verification_token = Column(String, unique=True, nullable=True)

    # Timestamp set automatically at insert time
    generated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    # Distinguishes single PNG from bulk ZIP
    is_bulk = Column(Boolean, default=False, nullable=False)

    # Relationships
    user = relationship("User", back_populates="generated_certificates")
    template = relationship("Template", back_populates="generated_certificates")
