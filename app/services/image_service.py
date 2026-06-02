"""
image_service.py
----------------
Image-related business logic.

FRAMEWORK-AGNOSTIC — this module intentionally contains NO FastAPI types:
  - No UploadFile  (routes read bytes before calling in)
  - No HTTPException  (routes handle HTTP errors)
  - No FileResponse   (routes return responses)

Working at this level means this service can be used from:
  - HTTP routes (current use)
  - CLI scripts
  - Background task workers
  - Async queues (future)
  - Tests, without spinning up a FastAPI app
"""

import logging
import os
from pathlib import PurePosixPath

from PIL import Image, ImageOps

from app.utils.image_utils import remove_white_background

logger = logging.getLogger(__name__)


def save_uploaded_file(content: bytes, directory: str, filename: str) -> str:
    """
    Persist raw file bytes to disk and return the saved file path.

    Creates the target directory if it does not already exist, so callers
    do not need to call os.makedirs themselves.

    The filename is sanitized to prevent path traversal attacks
    (e.g. "../../etc/passwd" → "passwd").

    Args:
        content:   Raw bytes of the file to save.
        directory: Relative directory path (e.g. "uploads/templates").
        filename:  Filename to write (e.g. "cert_background.png").

    Returns:
        The relative file path where the file was saved,
        using forward slashes (e.g. "uploads/templates/cert_background.png").
    """
    # Sanitize filename — strip directory components to prevent path traversal
    safe_filename = PurePosixPath(filename).name if filename else "upload"
    safe_filename = safe_filename.replace("\x00", "").strip() or "upload"

    os.makedirs(directory, exist_ok=True)
    # Use forward slashes for consistency across platforms and URL usage
    file_path = os.path.join(directory, safe_filename).replace("\\", "/")
    with open(file_path, "wb") as buffer:
        buffer.write(content)
    return file_path


def composite_image_element(
    img: Image.Image,
    element,
    actual_img_width: int,
    actual_img_height: int,
) -> Image.Image:
    """
    Open, process, and composite a single image element onto the canvas.

    Handles the full pipeline for one image element:
      1. Open the source image from disk.
      2. Correct EXIF rotation (so phone photos aren't sideways).
      3. Detect whether the source already has an alpha channel.
      4. Strip white backgrounds from opaque images (e.g. JPEG logos).
      5. Resize using stored normalised dimensions.
      6. Clamp paste coordinates to canvas bounds (prevents Pillow crashes).
      7. Crop any overflow that extends past the canvas edge.
      8. Composite onto the base canvas using the overlay's alpha mask.

    If loading or processing the element fails for any reason, the original
    canvas is returned unchanged and the error is logged — a single bad
    element must not abort the entire certificate generation.

    Args:
        img:               The base canvas in RGBA mode.
        element:           A TemplateElement ORM object.  Expected attributes:
                             image_path (str), x (float), y (float),
                             width (float | None), height (float | None).
        actual_img_width:  Canvas width in pixels.
        actual_img_height: Canvas height in pixels.

    Returns:
        The modified PIL Image with the element composited on top.
        Returns the original image unchanged if an error occurs.
    """
    try:
        overlay_img = Image.open(element.image_path)

        # Correct any EXIF rotation embedded by cameras / smartphones
        overlay_img = ImageOps.exif_transpose(overlay_img)

        # Detect whether the source image already has an alpha channel.
        # JPEG files never do; PNG / GIF / WebP may or may not.
        has_alpha = overlay_img.mode in ("RGBA", "LA") or (
            overlay_img.mode == "P" and "transparency" in overlay_img.info
        )
        overlay_img = overlay_img.convert("RGBA")

        # Only strip backgrounds from images that had no native transparency.
        # Applying it to images with real transparency would destroy their edges.
        if not has_alpha:
            overlay_img = remove_white_background(overlay_img)

        # Resize to stored normalised dimensions if both width and height are set
        if element.width and element.height:
            real_w = max(1, int(element.width * actual_img_width))
            real_h = max(1, int(element.height * actual_img_height))
            overlay_img = overlay_img.resize((real_w, real_h), Image.Resampling.LANCZOS)

        # Convert normalised position (0–1) to pixel coordinates
        paste_x = int(element.x * actual_img_width)
        paste_y = int(element.y * actual_img_height)

        # Clamp to canvas bounds — Pillow raises an error if paste coords are out of range
        paste_x = max(0, min(paste_x, actual_img_width - 1))
        paste_y = max(0, min(paste_y, actual_img_height - 1))

        # Crop the overlay if it extends past the canvas edge
        max_w = actual_img_width - paste_x
        max_h = actual_img_height - paste_y
        if overlay_img.width > max_w or overlay_img.height > max_h:
            overlay_img = overlay_img.crop(
                (0, 0, min(overlay_img.width, max_w), min(overlay_img.height, max_h))
            )

        # Composite using the overlay's alpha channel so semi-transparent edges blend correctly
        img.paste(overlay_img, (paste_x, paste_y), overlay_img)

    except Exception as e:
        # Log and continue — a bad element must not abort the whole render
        logger.error("Error compositing image element '%s': %s", element.image_path, e)

    return img
