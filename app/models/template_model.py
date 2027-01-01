"""
template_model.py
-----------------
Database table model for certificate templates (`templates` table).

A template is one background image (e.g. a blank certificate design) plus
its pixel dimensions. All text fields, placeholders, and overlay images
placed on top of it are stored as child rows in `template_elements`.
"""

from sqlalchemy import Column, Integer, String, ForeignKey
from sqlalchemy.orm import relationship
from app.databases.connection import Base


class Template(Base):
    __tablename__ = "templates"

    # Unique auto-incrementing template ID
    id = Column(Integer, primary_key=True)
    # User-facing title shown in the dashboard and template vault
    name = Column(String, nullable=False)
    # Short note describing what the certificate is for
    description = Column(String, nullable=False)
    # Relative disk path to the uploaded background image (e.g. "uploads/templates/10.png")
    background_image = Column(String, nullable=False)
    # Pixel dimensions of the background image (also used as the Fabric.js canvas size)
    width = Column(Integer)
    height = Column(Integer)

    # Foreign key linking this template to its owning user
    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    # Relationship back to the User who owns this template
    user = relationship(
        "User",
        back_populates="templates"
    )

    # Deleting a template also deletes all elements placed on it
    elements = relationship(
        "TemplateElement",
        back_populates="template",
        cascade="all, delete"
    )

    # History rows keep template_name redundantly, so deleting a template
    # does NOT wipe out past certificate generation records
    generated_certificates = relationship(
        "GeneratedCertificate",
        back_populates="template",
        passive_deletes=True,
    )