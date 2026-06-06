from fastapi import Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.security_utils import security_utils
from app.stores.session import db_session
from app.models.user import User
from app.schemas.auth import UserCreate, UserLogin

class AuthService:

    def __init__(self, db: Session = Depends(db_session.get_db)):
        self.db = db

    def signup(self, user: UserCreate):
        self.validate_password_length(user.password)

        existing_user = self.db.query(User).filter(User.username == user.username).first()
        if existing_user:
            raise HTTPException(status_code=409, detail="Username already exists")

        db_user = User(
            name=user.name.strip(),
            username=user.username.strip(),
            passwordHash=security_utils.hash_password(user.password),
        )

        self.db.add(db_user)
        self.db.commit()

        return {"message": "Signup successful"}

    def login(self, user: UserLogin):
        self.validate_password_length(user.password)

        db_user = self.db.query(User).filter(User.username == user.username).first()

        if not db_user:
            raise HTTPException(status_code=401, detail="Invalid credentials")

        if not security_utils.verify_password(user.password, db_user.passwordHash):
            raise HTTPException(status_code=401, detail="Invalid credentials")

        token, expire = security_utils.create_token(db_user.id, db_user.name)

        return {
            "userId": db_user.id,
            "name": db_user.name,
            "token": token,
            "expiration": expire.isoformat(),
        }

    def validate_password_length(self, password: str):
        if len(password.encode("utf-8")) > 72:
            raise HTTPException(
                status_code=400,
                detail="Password is too long. Maximum supported length is 72 bytes.",
            )
        
