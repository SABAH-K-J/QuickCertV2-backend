"""
generation_routes.py
--------------------
HTTP route handlers for certificate generation.

Endpoints:
  POST /templates/{template_id}/generate        Single certificate (JSON body)
  POST /templates/{template_id}/generate-bulk   Batch from .csv / .xlsx upload

Responsibilities of this module:
  - Parse and validate incoming requests
  - Resolve Templates from the database (404 if not found)
  - Validate uploaded file formats (400 for unsupported types)
  - Delegate rendering to generation_service (framework-agnostic)
  - Persist a GeneratedCertificate history row after every successful generation
  - Return FileResponse (PNG for single, ZIP for bulk)

All rendering logic lives in:
  - app.services.generation_service

Authorization model:
  Both endpoints require authentication. Template lookup always includes
  Template.user_id == current_user.id, so a user cannot generate from
  another user's template by guessing the ID.

This file is the ONLY place in the generation flow that knows about FastAPI.
"""

import io
import logging
import os
import re
import uuid
import zipfile

import pandas as pd

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.config.app_config import FRONTEND_URL
from app.schemas.generation_schema import GenerateCertificateRequest
from app.models.template_model import Template
from app.models.user_model import User
from app.models.generated_certificate_model import GeneratedCertificate
from app.databases.connection import get_db
from app.services import generation_service
from app.utils.auth_utils import get_current_user
from app.deps import get_own_template

logger = logging.getLogger(__name__)

# Maximum rows allowed in a bulk generation CSV/XLSX
MAX_BULK_ROWS = 500

router = APIRouter(
    prefix="/templates",
    tags=["Generation"],
)


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

def _save_history(
    db: Session,
    user_id: int,
    template: Template,
    file_path: str,
    recipient: str | None,
    is_bulk: bool,
    verification_token: str | None = None,
) -> None:
    """
    Persist a GeneratedCertificate row.

    Called after every successful generation. Errors here are caught and
    logged — they must never abort the actual file response to the user.
    """
    try:
        record = GeneratedCertificate(
            user_id=user_id,
            template_id=template.id,
            template_name=template.name,
            recipient=recipient,
            file_path=file_path,
            is_bulk=is_bulk,
            verification_token=verification_token,
        )
        db.add(record)
        db.commit()
    except Exception as exc:
        db.rollback()
        logger.error("Failed to persist history record: %s", exc)


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.post("/{template_id}/generate")
async def generate_certificate(
    template_id: int,
    data: GenerateCertificateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Generate a single certificate PNG for one recipient (owner only).

    Accepts a JSON body with recipient fields (name, date, course, etc.).
    Returns the rendered PNG as a file download.
    Also persists a GeneratedCertificate history row.
    """
    template = get_own_template(template_id, current_user, db)

    # Convert Pydantic model → plain dict so generation_service receives
    # the same type as the bulk route (row.to_dict())
    data_dict = data.model_dump()
    
    include_qr = data_dict.pop("include_qr", False)

    verification_token = str(uuid.uuid4())
    verification_url = f"{FRONTEND_URL}/verify/{verification_token}" if include_qr else None

    output_path = generation_service.generate_certificate(
        template,
        data_dict,
        verification_url=verification_url,
    )

    # Persist history — recipient label is the {name} value if present
    recipient_label = str(data_dict.get("name", "")).strip() or None
    _save_history(
        db=db,
        user_id=current_user.id,
        template=template,
        file_path=output_path,
        recipient=recipient_label,
        is_bulk=False,
        verification_token=verification_token,
    )

    filename = output_path.split("/")[-1]
    return FileResponse(output_path, media_type="image/png", filename=filename)


@router.post("/{template_id}/generate-bulk")
async def generate_bulk(
    template_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Generate one certificate per row in an uploaded spreadsheet (owner only).

    Accepted formats: .csv, .xlsx

    Process:
      1. Validate template exists and is owned by current user.
      2. Parse the spreadsheet into a DataFrame.
      3. Enforce row limit (MAX_BULK_ROWS).
      4. Create an isolated output directory for this batch.
      5. Loop each row — generate a certificate, skip and log on error.
      6. Zip all successful certificates.
      7. Persist a GeneratedCertificate history row for the batch.
      8. Return the ZIP as a file download.

    Filenames inside the ZIP are derived from the "name" column (sanitised),
    with a short UUID suffix to prevent collisions when two recipients share
    a name.
    """
    # --- Step 1: Resolve template (ownership-checked) ---
    template = get_own_template(template_id, current_user, db)

    # --- Step 2: Parse the uploaded spreadsheet ---
    fname = file.filename or ""
    if fname.endswith(".csv"):
        df = pd.read_csv(file.file)
    elif fname.endswith(".xlsx"):
        contents = await file.read()
        excel_buffer = io.BytesIO(contents)
        df = pd.read_excel(excel_buffer, engine="openpyxl")
    else:
        raise HTTPException(
            status_code=400,
            detail="Unsupported file format. Please upload a .csv or .xlsx file.",
        )

    if df.empty:
        raise HTTPException(
            status_code=400,
            detail="The uploaded spreadsheet contains no data rows.",
        )

    # --- Step 3: Enforce row limit ---
    if len(df) > MAX_BULK_ROWS:
        raise HTTPException(
            status_code=400,
            detail=f"Spreadsheet has {len(df)} rows. Maximum allowed: {MAX_BULK_ROWS}.",
        )

    # --- Step 4: Create an isolated output directory for this batch ---
    # Using a UUID ensures concurrent requests don't write into each other's dirs
    batch_id = str(uuid.uuid4())[:8]           # short prefix is readable enough
    output_dir = f"generated/{batch_id}"
    os.makedirs(output_dir, exist_ok=True)

    # --- Step 5: Generate one certificate per row ---
    generated_files: list[str] = []
    failed_rows: list[dict] = []

    for row_index, row in df.iterrows():
        # Convert the pandas row to a plain dict so generation_service
        # can do data.get("name") etc. — same interface as single-cert route
        row_data = row.to_dict()

        # Build a human-readable, collision-safe filename.
        # Sanitise: keep only alphanumeric, underscore, hyphen.
        raw_name = str(row_data.get("name", f"certificate_{row_index}"))
        safe_name = re.sub(r"[^a-zA-Z0-9_-]", "_", raw_name)
        short_uid = str(uuid.uuid4())[:6]
        cert_filename = f"{safe_name}_{short_uid}.png"

        try:
            cert_path = generation_service.generate_certificate(
                template,
                row_data,
                output_dir=output_dir,
                filename=cert_filename,
            )
            generated_files.append(cert_path)

        except Exception as e:
            # A single bad row must NOT abort the entire batch.
            # Log the failure and continue to the next row.
            logger.warning(
                "Bulk row %d failed (name=%r): %s",
                row_index, raw_name, e,
            )
            failed_rows.append({"row": row_index, "name": raw_name, "error": str(e)})

    if not generated_files:
        raise HTTPException(
            status_code=500,
            detail="No certificates could be generated. Check that your spreadsheet columns match the template placeholders.",
        )

    # --- Step 6: Zip all generated certificates ---
    zip_path = f"{output_dir}/certificates.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zipf:
        for cert_file in generated_files:
            # Store files flat inside the ZIP (no subdirectory paths)
            zipf.write(cert_file, os.path.basename(cert_file))

        # Include a simple error log if any rows failed
        if failed_rows:
            error_lines = ["row,name,error"]
            for fail in failed_rows:
                # Escape commas in the error message
                safe_err = str(fail["error"]).replace(",", ";")
                error_lines.append(f"{fail['row']},{fail['name']},{safe_err}")
            error_log = "\n".join(error_lines)
            zipf.writestr("errors.csv", error_log)

    # --- Step 7: Persist batch history row ---
    success_count = len(generated_files)
    fail_count = len(failed_rows)
    recipient_label = f"{success_count} recipient{'s' if success_count != 1 else ''}"
    if fail_count:
        recipient_label += f" ({fail_count} failed)"

    _save_history(
        db=db,
        user_id=current_user.id,
        template=template,
        file_path=zip_path,
        recipient=recipient_label,
        is_bulk=True,
    )

    logger.info(
        "Bulk generation complete: template=%d success=%d failed=%d user=%d",
        template_id, success_count, fail_count, current_user.id,
    )

    # --- Step 8: Return the ZIP ---
    return FileResponse(
        zip_path,
        media_type="application/zip",
        filename="certificates.zip",
    )
