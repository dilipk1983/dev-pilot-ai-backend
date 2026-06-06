
from app.services.auth_service import AuthService 
from fastapi import APIRouter, Depends
from app.schemas.auth import UserCreate, UserLogin

router = APIRouter(prefix="/api/auth", tags=["auth"]) 

@router.post("/signup")
def signup(user: UserCreate, auth: AuthService = Depends(AuthService)):
    return auth.signup(user)


@router.post("/login")
def login(user: UserLogin, auth: AuthService = Depends(AuthService)):
    return auth.login(user)
