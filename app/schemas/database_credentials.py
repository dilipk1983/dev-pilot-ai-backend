from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class DatabaseCredentialBase(BaseModel):
    name: str
    host: str
    port: int
    database: str
    username: str
    password: str
    databaseType: str


class DatabaseCredentialCreate(DatabaseCredentialBase):
    pass


class DatabaseCredentialUpdate(DatabaseCredentialBase):
    pass


class DatabaseCredentialOut(DatabaseCredentialBase):
    id: int
    created: Optional[datetime] = None
    modified: Optional[datetime] = None

    class Config:
        orm_mode = True
