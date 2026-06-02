"""
generation_service.py
---------------------
Certificate rendering business logic.

FRAMEWORK-AGNOSTIC — this module intentionally contains NO FastAPI types:
  - No HTTPException
  - No FileResponse
  - No UploadFile
  - No database session (db)

The service receives FULLY PREPARED objects from the route:
  - A Template ORM object (already validated to exist, with .elements loaded)
  - A plain dict with recipient field values (name, date, course, etc.)
  - Optional output_dir and filename to control where the file is saved

Using a plain dict (instead of a Pydantic model) makes the service
usable from both single-generation routes AND bulk-generation loops
(which produce dicts via pandas row.to_dict()) without any conversion
happening inside the service itself.

Returns a plain file path string; the route wraps it in a FileResponse.
"""

import logging
import os
import uuid
import qrcode

from PIL import Image, ImageDraw, ImageOps

logger = logging.getLogger(__name__)

from app.utils.font_utils import get_font
from app.utils.coordinate_utils import calculate_text_xy
from app.services.image_service import composite_image_element


def generate_certificate(
    template,
    data: dict,
    output_dir: str = "generated",
    filename: str | None = None,
    verification_url: str | None = None,
) -> str:
    """
    Render a certificate PNG from a template and a recipient data dict.

    Pipeline:
      1. Open the background image and correct EXIF rotation.
      2. Convert to RGBA for alpha compositing.
      3. For each element in template.elements (in DB order):
           - Image elements  → delegate to image_service.composite_image_element()
           - Text elements   → resolve font → calculate position → draw text
      4. Save output to output_dir / filename.
      5. Return the relative file path.

    Args:
        template:   A fully loaded Template ORM object.
                    Must have .background_image, .width, .height, .elements.
        data:       Plain dict mapping placeholder names → recipient values.
                    e.g. {"name": "Alice", "date": "2024-01-01", "course": "Python"}
                    Missing keys silently render as empty strings.
        output_dir: Directory to save the generated file into.
                    Defaults to "generated/".  Bulk routes pass a per-batch
                    subdirectory (e.g. "generated/<batch_uuid>/") so individual
                    certificates don't collide with each other.
        filename:   Filename for the output PNG (without directory).
                    Defaults to a random UUID if not provided.

    Returns:
        Relative path of the generated PNG (e.g. "generated/abc123/alice.png").
    """
    # --- 1. Open and normalise the base image ---
    img = Image.open(template.background_image)

    # Correct any EXIF rotation so portrait JPEGs aren't sideways
    img = ImageOps.exif_transpose(img)

    # RGBA required for alpha compositing when pasting image elements
    img = img.convert("RGBA")

    draw = ImageDraw.Draw(img)

    # Use stored dimensions; fall back to actual pixel size.
    # Stored dimensions match the Fabric.js canvas for correct normalised → pixel conversion.
    actual_img_width = template.width or img.width
    actual_img_height = template.height or img.height

    # --- 2. Render each element in DB order ---
    for element in template.elements:

        # ── Image element ──────────────────────────────────────────────────────
        if element.element_type == "image" and element.image_path:
            img = composite_image_element(img, element, actual_img_width, actual_img_height)
            # Refresh draw handle in case composite_image_element returned a new Image object
            draw = ImageDraw.Draw(img)
            continue

        # ── Text element ───────────────────────────────────────────────────────
        # Use the element's stored static content by default
        text = element.content or ""

        if element.placeholder_type:
            # Look up the placeholder key in the recipient dict.
            # dict.get() with "" default means missing spreadsheet columns
            # render as blank rather than crashing the generation.
            text = str(data.get(element.placeholder_type, "") or "")

        # Resolve font (falls back to Arial for unrecognised family names)
        font = get_font(element.font_family, element.font_size)

        # Calculate final pixel (x, y) — corrects for alignment + Pillow bbox padding
        x, y = calculate_text_xy(
            draw=draw,
            text=text,
            font=font,
            element_x=element.x,
            element_y=element.y,
            actual_img_width=actual_img_width,
            actual_img_height=actual_img_height,
            alignment=element.alignment,
        )

        draw.text((x, y), text, fill=element.color, font=font)

    # --- 3. QR Verification ---
    if verification_url:
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=5,
            border=2,
        )
        qr.add_data(verification_url)
        qr.make(fit=True)
        
        qr_img = qr.make_image(fill_color="black", back_color="white").convert("RGBA")
        
        # Scale QR appropriately based on the image size (say, 10% of width)
        qr_width = int(actual_img_width * 0.1)
        if qr_width < 100:
            qr_width = 100
            
        aspect_ratio = qr_img.height / qr_img.width
        qr_height = int(qr_width * aspect_ratio)
        qr_img = qr_img.resize((qr_width, qr_height), Image.Resampling.LANCZOS)
        
        # Position at bottom right with 20px padding
        padding = 20
        qr_x = actual_img_width - qr_width - padding
        qr_y = actual_img_height - qr_height - padding
        
        # Ensure we don't go off-screen
        qr_x = max(0, qr_x)
        qr_y = max(0, qr_y)
        
        img.alpha_composite(qr_img, (qr_x, qr_y))

    # --- 4. Save the rendered output ---
    os.makedirs(output_dir, exist_ok=True)

    # Use the provided filename or fall back to a UUID-based one
    if filename is None:
        filename = f"{uuid.uuid4()}.png"

    output_path = os.path.join(output_dir, filename).replace("\\", "/")
    img.save(output_path)

    return output_path
