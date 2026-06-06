from datetime import datetime
from fastapi import Depends, HTTPException
from sqlalchemy.orm import Session
from app.dependencies import get_current_user_id
from app.core.security_utils import security_utils
from app.stores.session import db_session
from app.models.database_credentials import DatabaseCredential
from app.models.user import User
from app.schemas.database_credentials import DatabaseCredentialCreate, DatabaseCredentialOut, DatabaseCredentialUpdate

class DatabaseCredentialsService:

    def __init__(self, 
                 db: Session = Depends(db_session.get_db), 
                 current_user_id: int = Depends(get_current_user_id)):
        self.db = db
        self.current_user_id = current_user_id


    def get_credentials(self) -> list[DatabaseCredentialOut]:
        user = self.db.query(User).filter(User.id == self.current_user_id).first()
        if not user:
            raise HTTPException(status_code=401, detail="User not found")

        items = (
            self.db.query(DatabaseCredential)
            .filter(DatabaseCredential.created_by == user.id)
            .all()
        )

        return [self.__to_credential_out(item) for item in items]


    def add_credential(self, payload: DatabaseCredentialCreate):
    
        user = self.db.query(User).filter(User.id == self.current_user_id).first()
        if not user:
            raise HTTPException(status_code=401, detail="User not found")
    
        db_item = DatabaseCredential(
            name=payload.name,
            host=payload.host,
            port=payload.port,
            database=payload.database,
            username=payload.username,
            passwordHash=security_utils.encrypt_credential_secret(payload.password),
            databaseType=payload.databaseType,
            created_by=user.id,
        )
    
        self.db.add(db_item)
        self.db.commit()
        self.db.refresh(db_item)
        return self.__to_credential_out(db_item)


    def update_credential(self, credential_id: int, payload: DatabaseCredentialUpdate):   
        user = self.db.query(User).filter(User.id == self.current_user_id).first()
        if not user:
            raise HTTPException(status_code=401, detail="User not found")

        db_item = (
            self.db.query(DatabaseCredential)
            .filter(
                DatabaseCredential.id == credential_id,
                DatabaseCredential.created_by == user.id,
            )
            .first()
        )

        if not db_item:
            raise HTTPException(status_code=404, detail="Credential not found")

        db_item.name = payload.name
        db_item.host = payload.host
        db_item.port = payload.port
        db_item.database = payload.database
        db_item.username = payload.username
        db_item.passwordHash = security_utils.encrypt_credential_secret(payload.password)
        db_item.databaseType = payload.databaseType
        db_item.modified = datetime.utcnow()

        self.db.commit()
        self.db.refresh(db_item)
        return self.__to_credential_out(db_item)


    def delete_credential(self, credential_id: int):
        user = self.db.query(User).filter(User.id == self.current_user_id).first()
        if not user:
            raise HTTPException(status_code=401, detail="User not found")

        db_item = (
            self.db.query(DatabaseCredential)
            .filter(
                DatabaseCredential.id == credential_id,
                DatabaseCredential.created_by == user.id,
            )
            .first()
        )

        if not db_item:
            raise HTTPException(status_code=404, detail="Credential not found")

        self.db.delete(db_item)
        self.db.commit()
        return None


    def __to_credential_out(self, item: DatabaseCredential) -> DatabaseCredentialOut:
        try:
            decrypted_password = (
                security_utils.decrypt_credential_secret(item.passwordHash) if item.passwordHash else ""
            )
        except ValueError:
            raise HTTPException(status_code=500, detail="Stored credential password cannot be decrypted")

        return DatabaseCredentialOut(
            id=item.id,
            name=item.name,
            host=item.host,
            port=item.port,
            database=item.database,
            username=item.username,
            password=decrypted_password,
            databaseType=item.databaseType,
            created=item.created,
            modified=item.modified,
        )