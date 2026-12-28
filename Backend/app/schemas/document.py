from datetime import datetime
from pydantic import BaseModel, ConfigDict
from typing import Literal
from pydantic import Field

class VersionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    version_number: int
    note: str
    file_type: str
    file_size: int
    uploaded_at: datetime

class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    tags: str
    category_id: int | None
    status: str
    created_at: datetime
    versions: list[VersionOut]

class DocumentUpdate(BaseModel):
    name: str = Field(None, min_length=1)
    status: Literal["active", "archived"] = None    
    category_id: int | None = Field(None, ge=1, le=2_147_483_647)


class DocumentPage(BaseModel):
    total: int
    page: int
    size: int
    items: list[DocumentOut]