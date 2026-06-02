"""
certificate_routes.py
---------------------
HTTP route handlers for the /certificates resource.

Endpoints:
  GET /certificates/    List the authenticated user's generation history
                        (newest first, paginated via skip/limit query params)

Authorization:
  All endpoints require a valid JWT via get_current_user.
  Users can only see their own history — no cross-user access.
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.databases.connection import get_db
from app.models.user_model import User
from app.models.generated_certificate_model import GeneratedCertificate
from app.schemas.certificate_schema import GeneratedCertificateResponse
from app.utils.auth_utils import get_current_user

router = APIRouter(
    prefix="/certificates",
    tags=["Certificates"],
)


@router.get("/", response_model=list[GeneratedCertificateResponse])
async def list_certificates(
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(50, ge=1, le=200, description="Maximum records to return"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Return the authenticated user's generation history, newest first.

    Supports pagination via skip/limit query parameters.
    Default: first 50 records.
    """
    return (
        db.query(GeneratedCertificate)
        .filter(GeneratedCertificate.user_id == current_user.id)
        .order_by(GeneratedCertificate.generated_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
