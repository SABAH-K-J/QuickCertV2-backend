"""
auth_config.py
--------------
Authentication settings loaded from environment variables (.env).

These values are used by app/utils/auth_utils.py to sign and verify
JSON Web Tokens (JWTs) when users log in.
"""

import os
from dotenv import load_dotenv

# Read key=value pairs from the .env file into os.environ
load_dotenv()

# Secret string used to cryptographically sign JWT tokens.
# Keep this private and long/random in production.
SECRET_KEY = os.getenv("JWT_SECRET_KEY")

# Signing algorithm used for JWTs (HS256 = HMAC with SHA-256)
ALGORITHM = "HS256"

# How long a login token stays valid before the user must sign in again
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))