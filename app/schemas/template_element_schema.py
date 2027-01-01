"""
template_element_schema.py
--------------------------
Pydantic schemas for creating, updating, and returning template elements
(text blocks, dynamic placeholders, and overlay images placed on a canvas).

Note: x, y, width, and height are normalised fractions between 0.0 and 1.0.
"""

from pydantic import BaseModel


class TemplateElementCreate(BaseModel):
    """Request body for adding a new element to a template."""
    element_type: str                  # "text" or "image"
    placeholder_type: str | None = None  # e.g. "name", "course", "date"
    content: str | None = None         # Static/default text
    x: float                           # Normalised horizontal position (0.0–1.0)
    y: float                           # Normalised vertical position (0.0–1.0)
    width: float | None = None         # Normalised width (image elements)
    height: float | None = None        # Normalised height (image elements)
    font_size: int | None = None
    font_family: str | None = None
    color: str | None = None           # Hex colour string, e.g. "#12251D"
    alignment: str | None = None       # "left", "center", or "right"
    image_path: str | None = None


class TemplateElementResponse(BaseModel):
    """JSON structure returned for a stored template element."""
    id: int
    template_id: int
    placeholder_type: str | None = None
    element_type: str
    content: str | None = None
    x: float
    y: float
    font_size: int | None = None
    font_family: str | None = None
    color: str | None = None
    alignment: str | None = None
    width: float | None = None
    height: float | None = None
    image_path: str | None = None

    class Config:
        # Allow building directly from SQLAlchemy TemplateElement instances
        from_attributes = True


class TemplateElementUpdate(BaseModel):
    """Partial update payload (PATCH) — only provided fields are modified."""
    element_type: str | None = None
    placeholder_type: str | None = None
    content: str | None = None
    x: float | None = None
    y: float | None = None
    width: float | None = None
    height: float | None = None
    font_size: int | None = None
    font_family: str | None = None
    color: str | None = None
    alignment: str | None = None