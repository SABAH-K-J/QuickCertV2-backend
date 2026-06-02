"""
certificate_schema.py
---------------------
Pydantic schemas for the GeneratedCertificate resource.
"""

from datetime import datetime
from pydantic import BaseModel


class GeneratedCertificateResponse(BaseModel):
    id: int
    user_id: int
    template_id: int | None
    template_name: str
    recipient: str | None
    file_path: str
    generated_at: datetime
    is_bulk: bool

    model_config = {"from_attributes": True}


class VerificationResponse(BaseModel):
    valid: bool
    recipient: str | None = None
    template_name: str | None = None
    issued_at: datetime | None = None

