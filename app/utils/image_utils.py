"""
image_utils.py
--------------
Pure image helper functions with no framework dependencies.
These operate solely on PIL Image objects and numpy arrays.

NOTE: As rendering grows, additional PIL-level helpers (e.g. watermarking,
      canvas resizing) can be added here without touching any route or service.
"""

import numpy as np
from PIL import Image


def remove_white_background(img: Image.Image, threshold: int = 240) -> Image.Image:
    """
    Make near-white pixels transparent in an RGBA image.

    Samples the four corners to detect the background colour, then sets all
    pixels within `threshold` distance of that colour to fully transparent.
    Works well for logos saved as JPEG against a plain white or off-white
    background (which have no native alpha channel).

    Args:
        img:       A PIL Image already converted to RGBA mode.
        threshold: Pixel intensity floor (0–255).  Pixels whose RGB channels
                   are all within (255 - threshold) of the detected background
                   are made transparent.  Higher values are more aggressive.

    Returns:
        A new PIL Image in RGBA mode with the background removed.
    """
    data = np.array(img, dtype=np.uint8)
    r, g, b, a = data[:, :, 0], data[:, :, 1], data[:, :, 2], data[:, :, 3]

    # Sample background colour from all four corners and average them.
    # Averaging handles slight colour gradients in off-white backgrounds.
    corners = [
        data[0, 0, :3], data[0, -1, :3],
        data[-1, 0, :3], data[-1, -1, :3],
    ]
    bg = np.mean(corners, axis=0).astype(np.uint8)

    # Build a boolean mask of pixels "close" to the detected background colour
    close_to_bg = (
        (np.abs(r.astype(int) - int(bg[0])) < (255 - threshold)) &
        (np.abs(g.astype(int) - int(bg[1])) < (255 - threshold)) &
        (np.abs(b.astype(int) - int(bg[2])) < (255 - threshold))
    )

    # Set matched pixels to fully transparent (alpha = 0)
    data[close_to_bg, 3] = 0
    return Image.fromarray(data, "RGBA")
