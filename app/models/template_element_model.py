"""
template_element_model.py
-------------------------
Database table model for items placed on a template (`template_elements` table).

Each row is either:
  - A text element (`element_type == "text"`): static text OR a dynamic
    placeholder like `{name}`, `{course}`, `{date}`.
  - An image element (`element_type == "image"`): an uploaded logo/signature/seal.

KEY DESIGN IDEA — Normalised Coordinates:
  Positions (x, y) and image sizes (width, height) are stored as fractions
  between 0.0 and 1.0 (e.g. x=0.5 means halfway across the certificate).
  That way the frontend editor and the backend Pillow renderer always agree,
  regardless of screen zoom or image resolution.
"""

from sqlalchemy import Column, Integer, Float, Boolean, String, ForeignKey
from sqlalchemy.orm import relationship
from app.databases.connection import Base


class TemplateElement(Base):
    __tablename__ = "template_elements"

    id = Column(Integer, primary_key=True)
    # Parent template this element belongs to
    template_id = Column(
        Integer,
        ForeignKey("templates.id"),
        nullable=False
    )
    # "text" or "image"
    element_type = Column(String, nullable=False)
    # If set (e.g. "name", "course", "date"), this text is replaced during generation.
    # If None, `content` is rendered as fixed static text.
    placeholder_type = Column(String, nullable=True)
    # Default/static text shown on the canvas (and rendered when placeholder_type is None)
    content = Column(String, nullable=True)
    # Normalised position (0.0 to 1.0) relative to template width & height
    x = Column(Float, nullable=False)
    y = Column(Float, nullable=False)
    # Styling fields (used for text elements)
    font_size = Column(Integer, nullable=True)
    font_family = Column(String, nullable=True)
    color = Column(String, nullable=True)
    alignment = Column(String, nullable=True)  # "left", "center", or "right"
    # Relative disk path for image elements (e.g. "uploads/elements/<uuid>_logo.png")
    image_path = Column(String, nullable=True)
    # Whether this element should be shown/rendered
    is_visible = Column(Boolean, default=True)
    # Normalised size (0.0 to 1.0) used when resizing image elements
    width = Column(Float, nullable=True)
    height = Column(Float, nullable=True)

    # Relationship back to the owning Template
    template = relationship(
        "Template",
        back_populates="elements"
    )