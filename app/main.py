"""
main.py
-------
FastAPI application entry point for the QuickCert API.

Responsibilities:
  - Create database tables on startup (if they don't already exist)
  - Mount static file directories so uploaded images are accessible via HTTP
  - Register all route routers
  - Configure CORS, rate limiting, and security middleware
  - Expose root and health-check endpoints

Router layout:
  auth_routes             → POST /auth/register, POST /auth/login, GET /auth/me
  template_routes         → GET/POST/PATCH/DELETE /templates/...
  template_element_routes → GET/POST/PATCH/DELETE /templates/{id}/elements/...
  generation_routes       → POST /templates/{id}/generate[|-bulk]
  certificate_routes      → GET /certificates/
  verify_routes           → GET /verify/{token}
"""

import logging
import os

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

from dotenv import load_dotenv

load_dotenv()

from app.databases.connection import engine, Base

# Import models so SQLAlchemy registers them with Base before create_all runs.
# Even though these aren't used directly here, the imports are required.
from app.models.user_model import User                                      # noqa: F401
from app.models.template_model import Template                              # noqa: F401
from app.models.template_element_model import TemplateElement               # noqa: F401
from app.models.generated_certificate_model import GeneratedCertificate     # noqa: F401

# Route routers — each file covers a distinct concern
from app.routes.auth_routes import router as auth_router
from app.routes import template_routes          # CRUD for /templates
from app.routes import template_element_routes  # CRUD for /templates/{id}/elements
from app.routes import generation_routes        # POST /templates/{id}/generate
from app.routes import verify_routes
from app.routes.certificate_routes import router as certificate_router  # GET /certificates/

# ── Logging ───────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO").upper(),
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)

# Note: database tables are managed via Alembic migrations (`alembic upgrade head`),
# rather than calling Base.metadata.create_all() automatically on startup.

# ── Rate limiter ──────────────────────────────────────────────────────────────
limiter = Limiter(key_func=get_remote_address)

# Determine if we are running in production
is_prod = os.getenv("ENVIRONMENT", "development").lower() == "production"

app = FastAPI(
    title="QuickCert API", 
    version="1.0.0",
    docs_url=None if is_prod else "/docs",
    redoc_url=None if is_prod else "/redoc",
    openapi_url=None if is_prod else "/openapi.json",
)

# Attach rate limiter to app state so route decorators can find it
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# ── CORS ──────────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "").split(","),
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

# ── Static file mounts ────────────────────────────────────────────────────────
# Serve uploaded files (backgrounds, element images) as static assets.
# Accessible at /uploads/<filename> in the browser and Fabric.js canvas.
os.makedirs("uploads", exist_ok=True)
app.mount(
    "/uploads",
    StaticFiles(directory="uploads"),
    name="uploads",
)

# Serve generated certificates as static assets.
# Accessible at /generated/<batch_id>/<filename> — used by the history dashboard
# so users can re-download past certificates without hitting a generation endpoint.
os.makedirs("generated", exist_ok=True)
app.mount(
    "/generated",
    StaticFiles(directory="generated"),
    name="generated",
)

# ── Register routers ──────────────────────────────────────────────────────────
app.include_router(auth_router)
app.include_router(template_routes.router)
app.include_router(template_element_routes.router)
app.include_router(generation_routes.router)
app.include_router(certificate_router)
app.include_router(verify_routes.router)

@app.on_event("startup")
async def startup_event():
    # Log critical configuration on startup (without secrets)
    logger.info("=== QuickCert API Starting Up ===")
    logger.info("Environment: %s", os.getenv("ENVIRONMENT", "development"))
    logger.info("CORS Origins: %s", os.getenv("CORS_ORIGINS", "Not set"))
    logger.info("Frontend URL: %s", os.getenv("FRONTEND_URL", "Not set"))
    logger.info("Database: %s", "PostgreSQL" if os.getenv("DATABASE_URL", "").startswith("postgres") else "SQLite")
    logger.info("=================================")

@app.get("/")
async def root():
    """Root endpoint — confirms the API is up and reachable."""
    return {"message": "Up & Running"}


@app.get("/health")
async def health():
    """Health-check endpoint — used by monitoring tools and deployment checks."""
    return {"status": "healthy"}
