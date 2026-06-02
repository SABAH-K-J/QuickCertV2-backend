from pydantic import BaseModel

class TemplateCreate(BaseModel):
    name:str
    description: str

class TemplateResponse(BaseModel):
    id:int
    name:str
    description:str
    background_image: str | None = None
    width:int
    height:int

    class Config:
        from_attributes = True

class TemplateUpdate(BaseModel):
    name: str | None = None
    description: str | None = None