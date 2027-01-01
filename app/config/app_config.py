"""
app_config.py
-------------
Application-wide configuration read from environment variables (.env).

Why separate config from code?
  - Different environments (local dev, staging, production) use different URLs.
  - Keeping URLs in environment variables lets you deploy the exact same code
    to Render, Docker, or your laptop just by changing `.env`.
"""

import os
from dotenv import load_dotenv

# Load variables from backend/.env into Python's os.environ dictionary
load_dotenv()

# Base URL of the frontend app (used when building QR verification links like
# `${FRONTEND_URL}/verify/<token>` inside generated certificates).
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5173")

# Comma-separated list of website origins allowed to make browser requests to
# this API (Cross-Origin Resource Sharing / CORS). Splitting and stripping
# converts "https://a.com, https://b.com" -> ["https://a.com", "https://b.com"].
CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", "http://localhost:5173,http://localhost:8080").split(",")
    if origin.strip()
]
