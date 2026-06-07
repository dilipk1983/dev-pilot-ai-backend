import os

from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.auth_api import router as auth_router
from app.api.cards_api import router as cards_router
from app.api.chat_api import router as chat_router
from app.api.database_credentials_api import router as database_credentials_router
from app.stores.session import db_session

db_session.Base.metadata.create_all(bind=db_session.engine)

app = FastAPI()

cors_origins = os.getenv("CORS_ORIGINS", "http://localhost:5000,http://127.0.0.1:5000")
allowed_origins = [origin.strip() for origin in cors_origins.split(",") if origin.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(cards_router)
app.include_router(chat_router)
app.include_router(database_credentials_router)
