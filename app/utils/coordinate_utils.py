"""
coordinate_utils.py
-------------------
Coordinate and text-positioning math helpers.

All functions are pure (no I/O, no DB, no framework dependencies) and
operate only on PIL drawing primitives and numeric values.

The core job here is translating the normalised (0.0–1.0) coordinates
stored in the database into actual pixel positions for PIL, accounting
for alignment and Pillow's internal glyph bbox padding so that the visual
output matches the Fabric.js canvas in the frontend exactly.

NOTE:  As rendering features grow (multiline wrapping, per-character
       effects, vertical alignment, etc.) a dedicated render_utils.py
       can be introduced.  For now all coordinate math lives here.
"""

from PIL import ImageDraw, ImageFont


def calculate_text_xy(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.FreeTypeFont,
    element_x: float,
    element_y: float,
    actual_img_width: int,
    actual_img_height: int,
    alignment: str,
) -> tuple[float, float]:
    """
    Convert a normalised (0–1) element position into pixel coordinates for
    ImageDraw.text(), accounting for text alignment and Pillow's bbox padding.

    --- WHY NORMALISED COORDINATES? ---
    Coordinates are stored as fractions of the canvas dimensions (0.0–1.0).
    This makes them resolution-independent: a certificate can be rendered at
    any output size and the element placement stays proportionally correct.

    --- ALIGNMENT SEMANTICS ---
    These mirror Fabric.js originX behaviour so the canvas and the generated
    image always match:
      "left"   → element_x is the LEFT edge of the text block.
      "center" → element_x is the HORIZONTAL CENTRE of the text block.
      "right"  → element_x is the RIGHT edge of the text block.

    --- VERTICAL OFFSET CORRECTION ---
    Pillow's textbbox() returns bbox[1] > 0 (internal top-padding above the
    ascender).  Subtracting it shifts the rendered glyph upward so its visual
    top lands exactly at real_y — matching how Fabric.js positions text with
    originY = "top".

    Args:
        draw:              PIL ImageDraw instance (needed for textbbox measurement).
        text:              The string to be rendered.
        font:              Resolved PIL FreeTypeFont.
        element_x:         Normalised x position (0.0 – 1.0).
        element_y:         Normalised y position (0.0 – 1.0).
        actual_img_width:  Canvas width in pixels.
        actual_img_height: Canvas height in pixels.
        alignment:         One of "left", "center", or "right".

    Returns:
        (x, y) pixel tuple to pass directly to ImageDraw.text().
    """
    # Convert normalised coordinates to pixel space
    real_x = element_x * actual_img_width
    real_y = element_y * actual_img_height

    # Measure the rendered text so we can offset for alignment
    bbox = draw.textbbox((0, 0), text, font=font)
    text_width = bbox[2] - bbox[0]

    # bbox[1] is Pillow's internal top-padding above the ascender.
    # Subtracting it makes the visual top of the glyph land at real_y.
    text_top_offset = bbox[1]

    # Apply horizontal alignment offset
    if alignment == "center":
        x = real_x - (text_width / 2)
    elif alignment == "right":
        x = real_x - text_width
    else:
        # "left" (default): real_x is the left edge, no offset needed
        x = real_x

    y = real_y - text_top_offset

    return x, y
