from datetime import datetime

from sqlalchemy import Column, DateTime, Integer, String
from sqlalchemy.orm import relationship

from app.stores.session import db_session


class User(db_session.Base):
    __tablename__ = "Users"

    id = Column("Id", Integer, primary_key=True, index=True)
    name = Column("Name", String(100), nullable=False)
    username = Column("Username", String(30), unique=True, index=True, nullable=False)
    passwordHash = Column("PasswordHash", String, nullable=False)
    created = Column("Created", DateTime, default=datetime.utcnow, nullable=False)
    modified = Column("Modified", DateTime, nullable=True)
    cards = relationship("Card", back_populates="user")
    chatSessions = relationship("ChatSession", back_populates="user")
