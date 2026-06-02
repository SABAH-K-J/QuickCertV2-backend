"""
deps.py
-------
Shared FastAPI dependencies and helpers used across multiple route modules.

Centralises common logic like template ownership checks so it doesn't
need to be duplicated in every route file.
"""

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.template_model import Template
from app.models.user_model import User


def get_own_template(
    template_id: int,
    current_user: User,
    db: Session,
) -> Template:
    """
    Fetch a template that belongs to current_user.

    Raises 404 if the template doesn't exist OR belongs to another user.
    We intentionally return 404 (not 403) to avoid leaking whether a given
    ID exists at all.
    """
    template = (
        db.query(Template)
        .filter(
            Template.id == template_id,
            Template.user_id == current_user.id,
        )
        .first()
    )
    if template is None:
        raise HTTPException(status_code=404, detail="Template not found")
    return template
