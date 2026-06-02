from sqlalchemy import Column, Integer, Float, Boolean, String, ForeignKey
from sqlalchemy.orm import relationship
from app.databases.connection import Base

class TemplateElement(Base):
    __tablename__ = "template_elements"
    id = Column(Integer,primary_key=True)
    template_id = Column(
        Integer,
        ForeignKey("templates.id"),
        nullable=False
        )
    element_type = Column(String, nullable=False)
    placeholder_type = Column(String, nullable=True)
    content = Column(String, nullable=True)
    x = Column(Float, nullable=False)
    y = Column(Float, nullable=False)
    font_size = Column(Integer, nullable=True)
    font_family = Column(String, nullable=True)
    color = Column(String, nullable=True)
    alignment = Column(String, nullable=True)
    image_path = Column(String, nullable=True)
    is_visible = Column(Boolean, default=True)
    width = Column(Float, nullable=True)
    height = Column(Float, nullable=True)
    template = relationship(
    "Template",
    back_populates="elements"
    )