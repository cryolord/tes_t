from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class NoteCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=255, example="Shopping list")
    content: str = Field(..., min_length=1, example="Milk, Eggs, Bread")
    tag: Optional[str] = Field(None, max_length=100, example="personal")


class NoteUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=255)
    content: Optional[str] = Field(None, min_length=1)
    tag: Optional[str] = Field(None, max_length=100)


class NoteOut(BaseModel):
    id: int
    title: str
    content: str
    tag: Optional[str]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
