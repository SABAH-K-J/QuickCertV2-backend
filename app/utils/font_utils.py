"""
font_utils.py
-------------
Font resolution helpers with dynamic Google Fonts downloading.
"""

import os
import re
import urllib.request
import logging
from PIL import ImageFont

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Local Font map: human-readable family name → relative path to the bundled TTF.
# ---------------------------------------------------------------------------
FONT_MAP: dict[str, str] = {
    "Arial": "assets/fonts/arial.ttf",
    "Times New Roman": "assets/fonts/times.ttf",
}

ALLOWED_FONTS = {
    "Arial",
    "Times New Roman",
    "Roboto",
    "Open Sans",
    "Lato",
    "Montserrat",
    "Playfair Display",
    "Merriweather",
    "Nunito",
    "Poppins",
    "Oswald",
}

DEFAULT_FONT_PATH = "assets/fonts/arial.ttf"
FONTS_DIR = "assets/fonts"

# We spoof an old Safari User-Agent to force Google Fonts API to return .ttf files
# instead of modern .woff2 files which Pillow doesn't fully support out of the box.
TTF_USER_AGENT = "Mozilla/5.0 (Macintosh; U; Intel Mac OS X 10_6_8; de-at) AppleWebKit/533.21.1 (KHTML, like Gecko) Version/5.0.5 Safari/533.21.1"


def download_google_font(font_family: str) -> str | None:
    """
    Downloads a .ttf file from Google Fonts if it doesn't already exist locally.
    Returns the path to the downloaded file, or None if it fails.
    """
    if font_family not in ALLOWED_FONTS:
        logger.warning("Font '%s' is not in ALLOWED_FONTS whitelist. Falling back.", font_family)
        return None

    safe_family_name = font_family.strip().lower().replace(" ", "_")
    target_path = os.path.join(FONTS_DIR, f"{safe_family_name}.ttf")

    if os.path.exists(target_path):
        return target_path

    logger.info("Downloading Google Font: %s", font_family)
    os.makedirs(FONTS_DIR, exist_ok=True)

    # 1. Fetch CSS from Google Fonts
    url = f"https://fonts.googleapis.com/css?family={font_family.replace(' ', '+')}"
    try:
        req = urllib.request.Request(url, headers={'User-Agent': TTF_USER_AGENT})
        with urllib.request.urlopen(req) as response:
            css_content = response.read().decode('utf-8')

        # 2. Extract the .ttf URL using regex
        # Look for src: url(https://...ttf)
        match = re.search(r"url\((https://[^)]+\.ttf)\)", css_content)
        if not match:
            logger.warning("Could not find a .ttf URL in Google Fonts CSS for %s", font_family)
            return None

        ttf_url = match.group(1)

        # 3. Download the actual .ttf file
        ttf_req = urllib.request.Request(ttf_url, headers={'User-Agent': TTF_USER_AGENT})
        with urllib.request.urlopen(ttf_req) as response:
            ttf_content = response.read()

        with open(target_path, "wb") as f:
            f.write(ttf_content)

        logger.info("Successfully downloaded and cached %s to %s", font_family, target_path)
        return target_path

    except Exception as e:
        logger.error("Failed to download Google Font '%s': %s", font_family, e)
        return None


def get_font(font_family: str, font_size: int) -> ImageFont.FreeTypeFont:
    """
    Resolve a font family name to a loaded PIL FreeTypeFont.
    Checks local FONT_MAP first. If missing, attempts to download from Google Fonts.
    Falls back to Arial if everything fails.
    """
    # 1. Check if it's explicitly in the local FONT_MAP
    if font_family in FONT_MAP:
        font_path = FONT_MAP[font_family]
    else:
        # 2. Try to download or use cached Google Font
        downloaded_path = download_google_font(font_family)
        if downloaded_path:
            font_path = downloaded_path
        else:
            font_path = DEFAULT_FONT_PATH

    try:
        return ImageFont.truetype(font_path, font_size)
    except Exception as e:
        logger.error("Error loading font %s: %s. Falling back to default.", font_path, e)
        try:
            return ImageFont.truetype(DEFAULT_FONT_PATH, font_size)
        except Exception:
            # Absolute fallback if even Arial is missing, load default Pillow bitmap font
            return ImageFont.load_default()
