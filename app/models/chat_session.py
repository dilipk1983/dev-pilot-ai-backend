from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from app.stores.session import db_session

class ChatSession(db_session.Base):
    __tablename__ = "ChatSessions"
    id = Column("Id", Integer, primary_key=True, index=True)
    name = Column("Name", String(100), nullable=False)
    created_by = Column("CreatedBy", Integer, ForeignKey("Users.Id"), nullable=False)
    created = Column("Created", DateTime, default=datetime.utcnow)
    modified = Column("Modified", DateTime, nullable=True)
    user = relationship("User", back_populates="chatSessions")
    messages = relationship("ChatMessage", back_populates="session", cascade="all, delete-orphan")