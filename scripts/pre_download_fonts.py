"""
pre_download_fonts.py
---------------------
Build-time helper script executed during `docker build`.

Downloads all allowed Google Fonts as `.ttf` files into `assets/fonts/`
ahead of time so the API server doesn't have to hit Google Fonts on the
first certificate generation request in production.
"""

import os
import sys

# Add the backend root directory to sys.path so `from app...` imports work
# when running this script directly (`python scripts/pre_download_fonts.py`).
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.utils.font_utils import ALLOWED_FONTS, download_google_font


def main():
    print("Pre-downloading all allowed Google Fonts...")
    for font in ALLOWED_FONTS:
        # Skip Arial and Times New Roman because they are already bundled locally
        if font not in ["Arial", "Times New Roman"]:
            download_google_font(font)
    print("Font pre-download complete.")


if __name__ == "__main__":
    main()
