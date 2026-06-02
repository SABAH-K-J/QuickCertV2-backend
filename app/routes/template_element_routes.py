"""
template_element_routes.py
--------------------------
HTTP route handlers for template elements, nested under /templates.

Endpoints:
  GET    /templates/{template_id}/elements                    List all elements
  POST   /templates/{template_id}/elements                    Create a text element
  PATCH  /templates/{template_id}/elements/{element_id}       Update an element
  DELETE /templates/{template_id}/elements/{element_id}       Delete an element
  POST   /templates/{template_id}/image-elements              Upload an image element

This router uses the same /templates prefix as template_routes.py so all
URLs remain identical (e.g. /templates/1/elements still works as before).

Responsibilities of this module:
  - Parse and validate incoming HTTP requests
  - Raise HTTP errors (401, 404) when appropriate
  - Delegate file I/O to image_service
  - Delegate DB queries to template_service

Authorization model:
  All endpoints require authentication. Ownership of the parent template is
  verified before any element operation — a user cannot access or modify
  elements belonging to another user's template, even by guessing IDs.

Business logic lives in:
  - app.services.template_service  (DB queries)
  - app.services.image_service     (file saving / file cleanup)
"""

import logging
import os
import uuid

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session

from app.schemas.template_element_schema import (
    TemplateElementCreate,
    TemplateElementResponse,
    TemplateElementUpdate,
)
from app.models.template_element_model import TemplateElement
from app.models.user_model import User
from app.databases.connection import get_db
from app.services import template_service, image_service
from app.utils.auth_utils import get_current_user
from app.utils.upload_utils import validate_image_upload, sanitize_filename
from app.deps import get_own_template

logger = logging.getLogger(__name__)

# Same prefix as template_routes so URL paths remain unchanged
router = APIRouter(
    prefix="/templates",
    tags=["Template Elements"],
)


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.get("/{template_id}/elements", response_model=list[TemplateElementResponse])
async def get_template_elements(
    template_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Return all elements belonging to the authenticated user's template."""
    template = get_own_template(template_id, current_user, db)
    return template.elements


@router.post("/{template_id}/elements", response_model=TemplateElementResponse)
async def create_template_element(
    template_id: int,
    element: TemplateElementCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Create a new text element on a template (owner only).

    Validates the parent template exists and is owned by the current user
    before creating the child record, to avoid orphaned elements.
    """
    # Confirm the parent template exists AND belongs to this user
    get_own_template(template_id, current_user, db)

    new_element = TemplateElement(
        template_id=template_id,
        element_type=element.element_type,
        placeholder_type=element.placeholder_type,
        content=element.content,
        x=element.x,
        y=element.y,
        font_size=element.font_size,
        font_family=element.font_family,
        color=element.color,
        alignment=element.alignment,
        width=element.width,
        height=element.height,
        image_path=element.image_path,
    )
    db.add(new_element)
    db.commit()
    db.refresh(new_element)
    return new_element


@router.patch(
    "/{template_id}/elements/{element_id}",
    response_model=TemplateElementResponse,
)
async def update_template_element(
    template_id: int,
    element_id: int,
    updated_data: TemplateElementUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Partially update an existing element (owner only).

    Accepts any subset of element fields (position, font, color, content, etc.).
    Only fields present in the request body are updated (exclude_unset).
    """
    # Ownership check on the parent template
    get_own_template(template_id, current_user, db)

    element = template_service.get_element(db, template_id, element_id)
    if element is None:
        raise HTTPException(status_code=404, detail="Element not found")

    # Only update fields that were explicitly provided in the request body
    update_data = updated_data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(element, key, value)

    db.commit()
    db.refresh(element)
    return element


@router.delete("/{template_id}/elements/{element_id}")
async def delete_template_element(
    template_id: int,
    element_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Delete a template element (owner only).

    For image elements, also removes the associated file from disk to
    prevent orphaned uploads from accumulating in uploads/elements/.
    """
    # Ownership check on the parent template
    get_own_template(template_id, current_user, db)

    element = template_service.get_element(db, template_id, element_id)
    if element is None:
        raise HTTPException(status_code=404, detail="Element not found")

    # Clean up the image file from disk when deleting an image element
    if element.element_type == "image" and element.image_path:
        if os.path.exists(element.image_path):
            try:
                os.remove(element.image_path)
            except OSError as e:
                logger.warning("Could not remove element image '%s': %s", element.image_path, e)

    db.delete(element)
    db.commit()
    return {"message": "Element deleted"}


@router.post("/{template_id}/image-elements")
async def create_image_element(
    template_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Upload an image file and attach it to a template as a new image element
    (owner only).

    The element is initially placed at a default position (top-left corner).
    The frontend immediately patches it with the real centred position and
    dimensions after rendering it on the Fabric.js canvas.

    A UUID prefix is added to the filename to prevent collisions when the
    same file is uploaded multiple times.
    """
    get_own_template(template_id, current_user, db)

    # Validate file type and size
    content = await validate_image_upload(file)

    # Prefix filename with UUID to avoid collisions on repeat uploads
    safe_name = sanitize_filename(file.filename or "image.png")
    filename = f"{uuid.uuid4()}_{safe_name}"

    file_path = image_service.save_uploaded_file(content, "uploads/elements", filename)

    # Default position top-left; frontend will PATCH with real centred coords
    new_element = TemplateElement(
        template_id=template_id,
        element_type="image",
        image_path=file_path,
        x=0.1,
        y=0.1,
    )
    db.add(new_element)
    db.commit()
    db.refresh(new_element)
    return new_element
