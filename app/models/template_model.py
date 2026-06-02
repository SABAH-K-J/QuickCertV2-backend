from sqlalchemy import Column, Integer, String, ForeignKey
from sqlalchemy.orm import relationship
from app.databases.connection import Base


class Template(Base):
    __tablename__ = "templates"
    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    description = Column(String, nullable=False)
    background_image = Column(String, nullable=False)
    width = Column(Integer)
    height = Column(Integer)

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    user = relationship(
        "User",
        back_populates="templates"
    )

    elements = relationship(
        "TemplateElement",
        back_populates="template",
        cascade="all, delete"
    )

    generated_certificates = relationship(
        "GeneratedCertificate",
        back_populates="template",
        passive_deletes=True,
    )