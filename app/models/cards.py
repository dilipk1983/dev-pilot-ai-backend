from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from app.stores.session import db_session

class Card(db_session.Base):
    __tablename__ = "Cards"
    id = Column("Id", Integer, primary_key=True, index=True)
    title = Column("Title", String(50), nullable=False)
    category = Column("Category", String(50))
    content = Column("Content", String)
    card_type = Column("CardType", String(50))
    created = Column("Created", DateTime, default=datetime.utcnow)
    modified = Column("Modified", DateTime, nullable=True)
    created_by = Column("CreatedBy", Integer, ForeignKey("Users.Id"), nullable=False)
    user = relationship("User", back_populates="cards")
