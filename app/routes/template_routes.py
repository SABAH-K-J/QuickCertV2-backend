"""
template_routes.py
------------------
HTTP route handlers for the /templates resource (CRUD only).

Endpoints:
  GET    /templates/                        List current user's templates
  GET    /templates/{template_id}           Get a single template (owned by current user)
  POST   /templates/                        Create a template (with background upload)
  PATCH  /templates/{template_id}           Update template metadata (name, description)
  PATCH  /templates/{template_id}/background   Replace the background image
  DELETE /templates/{template_id}           Delete a template

Responsibilities of this module:
  - Parse and validate incoming HTTP requests / form data
  - Raise HTTP errors (401, 403, 404) appropriately
  - Delegate file I/O to image_service
  - Delegate DB queries to template_service
  - Return serialised responses

Business logic lives in:
  - app.services.template_service  (DB queries)
  - app.services.image_service     (file saving)
Element and generation endpoints are in their own route files.

Authorization model:
  Every mutating endpoint and every fetch is gated by get_current_user.
  Queries always include Template.user_id == current_user.id so that
  users can never read or modify another user's data, even by guessing IDs.
"""

import logging
import os

from PIL import Image
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, Query
from sqlalchemy.orm import Session

from app.schemas.template_schema import TemplateResponse, TemplateUpdate
from app.models.template_model import Template
from app.models.user_model import User
from app.databases.connection import get_db
from app.services import template_service, image_service
from app.utils.auth_utils import get_current_user
from app.utils.upload_utils import validate_image_upload, sanitize_filename
from app.deps import get_own_template

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/templates",
    tags=["Templates"],
)


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.get("/", response_model=list[TemplateResponse])
async def get_templates(
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(50, ge=1, le=200, description="Maximum records to return"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Return all templates owned by the authenticated user (paginated)."""
    return (
        db.query(Template)
        .filter(Template.user_id == current_user.id)
        .offset(skip)
        .limit(limit)
        .all()
    )


@router.get("/{template_id}", response_model=TemplateResponse)
async def get_template(
    template_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Return a single template by ID — only if it belongs to the current user."""
    return get_own_template(template_id, current_user, db)


@router.post("/", response_model=TemplateResponse)
async def create_template(
    name: str = Form(...),
    description: str = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Create a new template owned by the authenticated user.

    Validates the uploaded image (type + size), saves it to disk,
    reads its pixel dimensions, and persists the Template record.
    """
    # Validate file type and size
    content = await validate_image_upload(file)
    safe_name = sanitize_filename(file.filename or "background.png")
    file_path = image_service.save_uploaded_file(content, "uploads/templates", safe_name)

    # Open the saved image just to read its dimensions for the DB record
    img = Image.open(file_path)
    width, height = img.size

    new_template = Template(
        name=name,
        description=description,
        background_image=file_path,
        width=width,
        height=height,
        user_id=current_user.id,
    )
    db.add(new_template)
    db.commit()
    db.refresh(new_template)

    logger.info(
        "Template created: id=%d name=%s user=%d",
        new_template.id, new_template.name, current_user.id,
    )
    return new_template


@router.patch("/{template_id}", response_model=TemplateResponse)
async def update_template(
    template_id: int,
    updated_data: TemplateUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Partially update editable metadata fields (name, description) on a template."""
    template = get_own_template(template_id, current_user, db)

    # Only update fields that were explicitly included in the request body
    update_data = updated_data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(template, key, value)

    db.commit()
    db.refresh(template)
    return template


@router.patch("/{template_id}/background")
async def update_background(
    template_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Replace the background image of an existing template (owner only)."""
    template = get_own_template(template_id, current_user, db)

    # Validate and save the new file
    content = await validate_image_upload(file)
    safe_name = sanitize_filename(file.filename or "background.png")
    file_path = image_service.save_uploaded_file(content, "uploads/templates", safe_name)

    # The sheet's pixel size is the canvas size; keep it in sync so normalised
    # element coordinates resolve against the new image immediately.
    try:
        with Image.open(file_path) as img:
            width, height = img.size
    except Exception:
        logger.exception("Could not read dimensions of new background '%s'", file_path)
        raise HTTPException(status_code=400, detail="Uploaded background is not a readable image.")

    # Remove the old background file if it exists
    if template.background_image and os.path.exists(template.background_image):
        try:
            os.remove(template.background_image)
        except OSError as e:
            logger.warning("Could not remove old background '%s': %s", template.background_image, e)

    template.background_image = file_path
    template.width = width
    template.height = height
    db.commit()
    db.refresh(template)
    return template


@router.delete("/{template_id}")
async def delete_template(
    template_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Permanently delete a template record and its associated files (owner only).

    Cleans up:
      - The background image file
      - Any image element files
    """
    template = get_own_template(template_id, current_user, db)

    # Clean up background image from disk
    if template.background_image and os.path.exists(template.background_image):
        try:
            os.remove(template.background_image)
        except OSError as e:
            logger.warning("Could not remove background '%s': %s", template.background_image, e)

    # Clean up image element files from disk
    for element in template.elements:
        if element.element_type == "image" and element.image_path:
            if os.path.exists(element.image_path):
                try:
                    os.remove(element.image_path)
                except OSError as e:
                    logger.warning("Could not remove element image '%s': %s", element.image_path, e)

    db.delete(template)
    db.commit()

    logger.info("Template deleted: id=%d user=%d", template_id, current_user.id)
    return {"message": "Template deleted"}