from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from app.stores.session import db_session

class ChatMessage(db_session.Base):
    __tablename__ = "ChatMessages"

    id = Column("Id", Integer, primary_key=True, index=True)
    session_id = Column("ChatSessionId", Integer, ForeignKey("ChatSessions.Id"), nullable= False)
    role = Column("Role", String(50), nullable=False)
    content = Column("Content", String)  
    created = Column("Created", DateTime, default=datetime.utcnow)
    modified = Column("Modified", DateTime, nullable=True)
    created_by = Column("CreatedBy", Integer, ForeignKey("Users.Id"), nullable=False)

    user = relationship("User")
    session = relationship("ChatSession", back_populates="messages")

