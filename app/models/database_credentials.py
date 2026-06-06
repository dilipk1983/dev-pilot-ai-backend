from datetime import datetime

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from app.stores.session import db_session


class DatabaseCredential(db_session.Base):
    __tablename__ = "DatabaseCredentials"

    id = Column("Id", Integer, primary_key=True, index=True)
    name = Column("Name", String(100), nullable=False)
    host = Column("Host", String(255), nullable=False)
    port = Column("Port", Integer, nullable=False, default=1433)
    database = Column("Database", String(100), nullable=False)
    username = Column("Username", String(100), nullable=False)
    passwordHash = Column("PasswordHash", String, nullable=True)
    databaseType = Column("DatabaseType", String(50), nullable=False)
    created_by = Column("CreatedBy", Integer, ForeignKey("Users.Id"), nullable=False)
    created = Column("Created", DateTime, default=datetime.utcnow, nullable=False)
    modified = Column("Modified", DateTime, nullable=True)

    user = relationship("User")
