import os
import sys

# Add the parent directory to sys.path so we can import app modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.utils.font_utils import ALLOWED_FONTS, download_google_font

def main():
    print("Pre-downloading all allowed Google Fonts...")
    for font in ALLOWED_FONTS:
        # Skip Arial and Times New Roman as they are handled locally
        if font not in ["Arial", "Times New Roman"]:
            download_google_font(font)
    print("Font pre-download complete.")

if __name__ == "__main__":
    main()
