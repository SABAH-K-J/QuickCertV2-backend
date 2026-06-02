"""
template_service.py
-------------------
Database query helpers for Templates and TemplateElements.

FRAMEWORK-AGNOSTIC — this module contains NO FastAPI types:
  - No HTTPException
  - No Request / Response objects

Functions return Python objects (ORM models) or None.
It is the caller's (route's) responsibility to translate None into
an appropriate HTTP error response (e.g. raise HTTPException 404).

This separation means these helpers are usable from:
  - HTTP routes (current use)
  - Background workers
  - CLI management scripts
  - Unit tests, without a running server
"""

from sqlalchemy.orm import Session

from app.models.template_model import Template
from app.models.template_element_model import TemplateElement


def get_template(db: Session, template_id: int) -> Template | None:
    """
    Fetch a single Template by primary key.

    Args:
        db:          SQLAlchemy database session.
        template_id: Primary key of the template to fetch.

    Returns:
        The Template ORM object if found, otherwise None.
    """
    return db.query(Template).filter(Template.id == template_id).first()


def get_element(
    db: Session,
    template_id: int,
    element_id: int,
) -> TemplateElement | None:
    """
    Fetch a single TemplateElement by its own ID and its owning template ID.

    Both IDs must match — this prevents accessing elements that belong to
    a different template than the one specified in the URL.

    Args:
        db:          SQLAlchemy database session.
        template_id: Primary key of the parent template.
        element_id:  Primary key of the element to fetch.

    Returns:
        The TemplateElement ORM object if found, otherwise None.
    """
    return db.query(TemplateElement).filter(
        TemplateElement.id == element_id,
        TemplateElement.template_id == template_id,
    ).first()
