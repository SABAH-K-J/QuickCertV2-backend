# QuickCert — Backend

Frontend repository: https://github.com/SABAH-K-J/QuickCertv2-frontend

Live frontend: https://quick-certv2.vercel.app/

## What this service does
FastAPI backend for QuickCert: authentication, template CRUD, element editing, background replacement, certificate generation (single PNG with optional QR verification, bulk ZIP), and public verification lookup.

## Stack
- FastAPI (Python)
- SQLAlchemy (SQLite locally, PostgreSQL in production via Neon)
- Alembic migrations
- Pillow (PIL) for image rendering
- slowapi rate limiting

## Key endpoints
- `/auth/register`, `/auth/login` — email/password JWT auth
- `/templates/` — create/list/update/delete templates
- `/templates/{id}/elements` — element CRUD + patch
- `/templates/{id}/background` — replace background image and persist dimensions
- `/generate/{id}` — single (with verification token + optional QR) and bulk (ZIP)
- `/verify/{token}` — public certificate verification record

## Environment
See `.env.example`:
- `DATABASE_URL`
- `JWT_SECRET_KEY`
- `CORS_ORIGINS`
- `FRONTEND_URL`
- `ENVIRONMENT`

## Development
```bash
cd backend
python -m venv .venv
.venv\Scripts\activate  # Windows
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

## Notes
- Templates are private to the owning account.
- Bulk generation does not create verification tokens; QR verification is only on individual generation.
- Generated files are served from unguessable public URLs.

## License
MIT. Free and open source.