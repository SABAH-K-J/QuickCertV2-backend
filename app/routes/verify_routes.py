import os
from fastapi import APIRouter, Depends, HTTPException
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
    Public endpoint to verify a certificate by token.
    No authentication required.
    """
    cert = db.query(GeneratedCertificate).filter(GeneratedCertificate.verification_token == token).first()
    if not cert:
        return {"valid": False}
    
    return {
        "valid": True,
        "recipient": cert.recipient,
        "template_name": cert.template_name,
        "issued_at": cert.generated_at
    }
