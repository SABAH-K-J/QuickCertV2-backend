"""
template_schema.py
------------------
Pydantic schemas that validate incoming request bodies and shape JSON
responses for the /templates API endpoints.
"""

from pydantic import BaseModel


class TemplateCreate(BaseModel):
    """Fields expected when creating a template (image is sent as UploadFile)."""
    name: str
    description: str


class TemplateResponse(BaseModel):
    """JSON structure returned to the frontend for a template record."""
    id: int
    name: str
    description: str
    background_image: str | None = None
    width: int
    height: int

    class Config:
        # Allow Pydantic to read attributes directly from SQLAlchemy ORM objects
        from_attributes = True


class TemplateUpdate(BaseModel):
    """Optional fields for partial template metadata updates (PATCH)."""
    name: str | None = None
    description: str | None = None