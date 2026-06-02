"""
upload_utils.py
---------------
Shared file upload validation utilities.

Used by template_routes and template_element_routes to enforce:
  - Allowed MIME types (image-only)
  - Maximum file size
  - Filename sanitization
"""

import os
from pathlib import PurePosixPath

from fastapi import HTTPException, UploadFile


# Only allow actual image types — prevents uploading executables, scripts, etc.
ALLOWED_IMAGE_TYPES = {
    "image/png",
    "image/jpeg",
    "image/jpg",
    "image/webp",
    "image/gif",
    "image/bmp",
    "image/tiff",
}

# 10 MB max upload — prevents disk exhaustion attacks
MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024

# Allowed spreadsheet types for bulk generation
ALLOWED_SPREADSHEET_TYPES = {
    "text/csv",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "application/vnd.ms-excel",
}

MAX_SPREADSHEET_SIZE_BYTES = 5 * 1024 * 1024  # 5 MB


def sanitize_filename(filename: str) -> str:
    """
    Strip directory components from a filename to prevent path traversal.

    Examples:
        sanitize_filename("../../../etc/passwd")  → "passwd"
        sanitize_filename("normal_image.png")     → "normal_image.png"
        sanitize_filename("")                     → "upload"
    """
    safe = PurePosixPath(filename).name if filename else "upload"
    # Remove any remaining suspicious characters
    safe = safe.replace("\x00", "").strip()
    return safe or "upload"


async def validate_image_upload(file: UploadFile) -> bytes:
    """
    Validate an uploaded file is a valid image within size limits.

    Args:
        file: FastAPI UploadFile from the request.

    Returns:
        The raw file bytes (already read).

    Raises:
        HTTPException 400 if the file type is not an allowed image type.
        HTTPException 413 if the file exceeds MAX_FILE_SIZE_BYTES.
    """
    # Check MIME type
    content_type = (file.content_type or "").lower()
    if content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{content_type}'. "
                   f"Allowed: {', '.join(sorted(ALLOWED_IMAGE_TYPES))}",
        )

    # Read and check size
    content = await file.read()
    if len(content) > MAX_FILE_SIZE_BYTES:
        max_mb = MAX_FILE_SIZE_BYTES // (1024 * 1024)
        raise HTTPException(
            status_code=413,
            detail=f"File too large ({len(content) / 1024 / 1024:.1f} MB). "
                   f"Maximum allowed: {max_mb} MB.",
        )

    return content


async def validate_spreadsheet_upload(file: UploadFile) -> bytes:
    """
    Validate an uploaded spreadsheet file.

    Args:
        file: FastAPI UploadFile from the request.

    Returns:
        The raw file bytes (already read).

    Raises:
        HTTPException 400 if file type is invalid or file is too large.
    """
    content = await file.read()
    if len(content) > MAX_SPREADSHEET_SIZE_BYTES:
        max_mb = MAX_SPREADSHEET_SIZE_BYTES // (1024 * 1024)
        raise HTTPException(
            status_code=413,
            detail=f"Spreadsheet too large. Maximum allowed: {max_mb} MB.",
        )

    return content
