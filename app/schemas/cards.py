from typing import Optional

from pydantic import BaseModel


class CardBase(BaseModel):
    title: str
    category: Optional[str] = None
    content: Optional[str] = None
    cardType: Optional[str] = None


class CardCreate(CardBase):
    pass


class CardUpdate(CardBase):
    pass


class CardOut(CardBase):
    id: int
    created: Optional[str]
    modified: Optional[str]
    created_by: int

    class Config:
        orm_mode = True
