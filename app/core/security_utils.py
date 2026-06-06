import base64
import hashlib
import os
from datetime import datetime, timedelta
import jwt
from cryptography.fernet import Fernet, InvalidToken
from passlib.context import CryptContext

class SecurityUtils:
    SECRET_KEY: str | None = None
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    pwd_context: CryptContext
    def __init__(self):
        self.SECRET_KEY = os.getenv("JWT_SECRET_KEY")
        if not self.SECRET_KEY:
            raise RuntimeError("JWT_SECRET_KEY is not set.")
        self.pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
    
    def hash_password(self, password: str):
        return self.pwd_context.hash(password)


    def verify_password(self, plain: str, hashed: str):
        return self.pwd_context.verify(plain, hashed)


    def create_token(self, user_id: int, name: str):
        expire = datetime.utcnow() + timedelta(minutes=self.ACCESS_TOKEN_EXPIRE_MINUTES)
    
        payload = {"user_id": user_id, "name": name, "exp": expire}
        token = jwt.encode(payload, self.SECRET_KEY, algorithm=self.ALGORITHM)
    
        return token, expire
    
    
    def decode_token(self, token: str):
        try:
            return jwt.decode(token, self.SECRET_KEY, algorithms=[self.ALGORITHM])
        except jwt.ExpiredSignatureError:
            return None
        except jwt.InvalidTokenError:
            return None
    
    
    def _get_credentials_cipher(self) -> Fernet:
        configured_key = os.getenv("DB_CREDENTIALS_ENCRYPTION_KEY")
        if not configured_key:
            raise RuntimeError("DB_CREDENTIALS_ENCRYPTION_KEY is not set.")
    
        normalized_key = configured_key.strip().strip('"').strip("'")
    
        try:
            return Fernet(normalized_key.encode("utf-8"))
        except ValueError:            
            derived_key = base64.urlsafe_b64encode(hashlib.sha256(normalized_key.encode("utf-8")).digest())
            return Fernet(derived_key)
    
      
    
    
    def encrypt_credential_secret(self, value: str) -> str:
        cipher = self._get_credentials_cipher()
        return cipher.encrypt(value.encode("utf-8")).decode("utf-8")
    
    
    def decrypt_credential_secret(self, value: str) -> str:
        cipher = self._get_credentials_cipher()
        try:
            return cipher.decrypt(value.encode("utf-8")).decode("utf-8")
        except InvalidToken as exc:
            raise ValueError("Unable to decrypt credential secret") from exc
    

security_utils = SecurityUtils()