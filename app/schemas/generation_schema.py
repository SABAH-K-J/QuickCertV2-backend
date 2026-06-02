"""
generation_schema.py
--------------------
Pydantic schemas for certificate generation requests.

Uses a dynamic dict model so templates with arbitrary placeholder fields
(beyond just name/date/course) work without schema changes.
"""

from pydantic import BaseModel


class GenerateCertificateRequest(BaseModel):
    """
    Dynamic generation request.

    Accepts arbitrary key-value pairs where keys match template placeholder
    names. Common fields include name, date, course, but templates can
    define any placeholder they need.

    Example:
        {"name": "Alice", "date": "2024-01-01", "course": "Python", "instructor": "Bob"}
    """

    class Config:
        # Allow arbitrary fields beyond the explicitly declared ones
        extra = "allow"

    # Commonly used fields (optional, for documentation/type hints)
    name: str | None = None
    date: str | None = None
    course: str | None = None