"""
verify_routes.py
----------------
Public HTTP route for verifying an issued certificate by its QR token.

Anyone with a verification link or token (e.g. an employer scanning the QR
code on a certificate) can check whether it exists in QuickCert without
creating an account or logging in. Only safe record fields are returned —
never the issuer's email, account ID, or spreadsheet data.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.databases.connection import get_db
from app.models.generated_certificate_model import GeneratedCertificate
from app.schemas.certificate_schema import VerificationResponse

router = APIRouter(
    prefix="/verify",
    tags=["Verify"],
)


@router.get("/{token}", response_model=VerificationResponse)
def verify_certificate(token: str, db: Session = Depends(get_db)):
    """
    Look up a certificate record by its unique verification token.

    Returns {"valid": False} if no matching record exists, or the recipient,
    template name, and issue timestamp if valid. No authentication required.
    """
    cert = (
        db.query(GeneratedCertificate)
        .filter(GeneratedCertificate.verification_token == token)
        .first()
    )
    if not cert:
        return {"valid": False}

    return {
        "valid": True,
        "recipient": cert.recipient,
        "template_name": cert.template_name,
        "issued_at": cert.generated_at
    }
