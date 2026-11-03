from pydantic import BaseModel

class TemplateElementCreate(BaseModel):
    element_type : str
    placeholder_type : str | None = None
    content : str | None = None
    x : float
    y : float
    width: float | None = None
    height: float | None = None
    font_size : int | None = None
    font_family : str | None = None
    color : str | None = None
    alignment : str | None = None
    image_path: str | None = None

class TemplateElementResponse(BaseModel):
    id : int
    template_id : int
    placeholder_type : str | None = None
    element_type : str
    content : str | None = None
    x : float
    y : float
    font_size : int | None = None
    font_family : str | None = None
    color : str | None = None
    alignment : str | None = None
    width : float | None = None
    height : float | None = None
    image_path: str | None = None
    class Config:
        from_attributes = True

class TemplateElementUpdate(BaseModel):
    element_type: str | None = None
    placeholder_type: str | None = None
    content: str | None = None
    x: float | None = None
    y: float | None = None
    width: float | None = None
    height: float | None = None
    font_size: int | None = None
    font_family: str | None = None
    color: str | None = None
    alignment: str | None = None