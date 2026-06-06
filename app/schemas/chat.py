from datetime import datetime
from typing import List

from pydantic import BaseModel


# 1. Define the structure of a single history message
class ChatMessage(BaseModel):
    role: str     # Will hold 'user' or 'ai'
    content: str  # Will hold the actual text message

# 2. Update your main payload request model
class ChatRequest(BaseModel):
    message: str
    history: List[ChatMessage]

class ChatResponse(BaseModel):
    reply: str

class SaveResponse(BaseModel):
    result: str
    sessionId: int
    name: str

class ChatSession(BaseModel):
    name: str
    messages: List[ChatMessage]


class ChatSessionSummary(BaseModel):
    id: int
    name: str
    created: datetime
    messageCount: int


class ChatSessionDetail(BaseModel):
    id: int
    name: str
    created: datetime
    messages: List[ChatMessage]
    

