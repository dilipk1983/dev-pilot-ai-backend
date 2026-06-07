import logging
from datetime import datetime

from sqlalchemy.orm import Session
from app.dependencies import get_current_user_id, get_current_user_name
from app.stores.session import db_session
from fastapi import Depends, HTTPException
from app.models.chat_history import ChatMessage as ChatMessageModel
from app.models.chat_session import ChatSession as ChatSessionModel
from app.schemas.chat import ChatMessage, ChatRequest, ChatResponse, ChatSession, ChatSessionDetail, ChatSessionSummary, SaveResponse
from app.models.user import User
from app.stores.vector_store import VectorStore
import os
from typing import Any, Dict, List
import httpx
from langchain.agents import create_agent
from langchain.chat_models import init_chat_model
from langchain.tools import tool
from langchain_tavily import TavilySearch

logger = logging.getLogger(__name__)


class ChatService:    
    BASE_INDEX_PATH = "faiss_cards_index"

    @staticmethod
    def __configure_ssl_env() -> None:
        """Share the same CA bundle across httpx (OpenAI) and requests (LangSmith)."""
        ca_bundle = os.getenv("OPENAI_CA_BUNDLE", "").strip()
        if not ca_bundle:
            return

        os.environ.setdefault("REQUESTS_CA_BUNDLE", ca_bundle)
        os.environ.setdefault("SSL_CERT_FILE", ca_bundle)
   
    def __init__(self, 
                 db: Session = Depends(db_session.get_db), 
                 current_user_id: int = Depends(get_current_user_id),
                 current_user_name: str = Depends(get_current_user_name)):
        self.db = db
        self.current_user_id = current_user_id
        self.current_user_name = current_user_name

    def chat(self, payload: ChatRequest):
        user = self.db.query(User).filter(User.id == self.current_user_id).first()
        if not user:
            raise HTTPException(status_code=401, detail="User not found")

        message = payload.message.strip()
        if not message:
            raise HTTPException(status_code=400, detail="Message cannot be empty")

        chat_history = payload.history
        
        try:        
            result = self.run_llm(message, chat_history=chat_history)
            return ChatResponse(reply=result["answer"])

        except RuntimeError as exc:
            logger.exception("Chat failed due to runtime configuration issue", extra={"user_id": self.current_user_id})
            raise HTTPException(status_code=400, detail=f"Chat configuration error: {exc}") from exc
        except HTTPException:
            raise
        except Exception as exc:
            logger.exception("Chat failed with unexpected error", extra={"user_id": self.current_user_id})
            raise HTTPException(status_code=503, detail="Chat service temporarily unavailable") from exc
    

    def save(self, chat_session: ChatSession) -> SaveResponse:
        user = self.db.query(User).filter(User.id == self.current_user_id).first()
        if not user:
            raise HTTPException(status_code=401, detail="User not found")
        
        if not chat_session.messages:
            raise HTTPException(status_code=400, detail="Chat messages cannot be empty")

        session_name = chat_session.name.strip() or f"Chat {datetime.utcnow().strftime('%Y-%m-%d %H:%M')}"
        
        db_chat_session = ChatSessionModel(
            name=session_name,
            created_by=user.id
        )
        self.db.add(db_chat_session)
        self.db.commit()
        self.db.refresh(db_chat_session)


        chat_messages = []
        for message in chat_session.messages:
            db_chat_message = ChatMessageModel(
                role=message.role, 
                content=message.content,                
                created_by=user.id,
                session_id=db_chat_session.id
            )
            chat_messages.append(db_chat_message)
           
        self.db.add_all(chat_messages)
        self.db.commit()

        return SaveResponse(result="success", sessionId=db_chat_session.id, name=db_chat_session.name)

    def list_saved_sessions(self) -> list[ChatSessionSummary]:
        user = self.db.query(User).filter(User.id == self.current_user_id).first()
        if not user:
            raise HTTPException(status_code=401, detail="User not found")

        sessions = (
            self.db.query(ChatSessionModel)
            .filter(ChatSessionModel.created_by == user.id)
            .order_by(ChatSessionModel.created.desc(), ChatSessionModel.id.desc())
            .all()
        )

        return [
            ChatSessionSummary(
                id=session.id,
                name=session.name,
                created=session.created,
                messageCount=len(session.messages),
            )
            for session in sessions
        ]

    def get_saved_session(self, session_id: int) -> ChatSessionDetail:
        user = self.db.query(User).filter(User.id == self.current_user_id).first()
        if not user:
            raise HTTPException(status_code=401, detail="User not found")

        session = (
            self.db.query(ChatSessionModel)
            .filter(
                ChatSessionModel.id == session_id,
                ChatSessionModel.created_by == user.id,
            )
            .first()
        )
        if not session:
            raise HTTPException(status_code=404, detail="Chat session not found")

        ordered_messages = sorted(
            session.messages,
            key=lambda message: (message.created or datetime.min, message.id),
        )

        return ChatSessionDetail(
            id=session.id,
            name=session.name,
            created=session.created,
            messages=[
                ChatMessage(role=message.role, content=message.content or "")
                for message in ordered_messages
            ],
        )

    def delete_saved_session(self, session_id: int) -> dict[str, str]:
        user = self.db.query(User).filter(User.id == self.current_user_id).first()
        if not user:
            raise HTTPException(status_code=401, detail="User not found")

        session = (
            self.db.query(ChatSessionModel)
            .filter(
                ChatSessionModel.id == session_id,
                ChatSessionModel.created_by == user.id,
            )
            .first()
        )
        if not session:
            raise HTTPException(status_code=404, detail="Chat session not found")

        self.db.delete(session)
        self.db.commit()

        return {"result": "success", "detail": "Chat session deleted"}
    

    def __get_user_index_path(self) -> str:
        return f"{self.BASE_INDEX_PATH}/user_{self.current_user_id}"
    
    def __retrieve_context(self, query: str):
        """Retrieve relevant user data from the vector store to help answer user queries."""

        vector_store = VectorStore(index_path=self.__get_user_index_path())
       
        retrieved_docs = vector_store.similarity_search(query, k=10)

        if not retrieved_docs:
            return "No synced card context found for this user."

        # Serialize documents for the model
        serialized = "\n\n".join(
            (f"Source: {doc.metadata.get('card_title', '')}\n\nContent: {doc.page_content}")
            for doc in retrieved_docs
        )

        return serialized

    def run_llm(self, query: str, chat_history: List[ChatMessage] = None) -> Dict[str, Any]:
        """
        Run the RAG pipeline to answer a query using retrieved documentation.
    
        Args:
            query: The user's question
            chat_history: List of past ChatMessage objects for conversational context
    
        Returns:
            Dictionary containing:
                - answer: The generated answer               
        """      
        self.__configure_ssl_env()
    
        @tool(response_format="content")
        def retrieve_context(query: str) -> str:
            """Retrieve relevant user card context for the current query."""
            return self.__retrieve_context(query)
            
        system_prompt = (
            "You are a helpful AI assistant that answers questions based on users cards information "
            "You have access to a tool that retrieves relevant cards. "
            "Use the tool to find relevant information before answering questions. "           
            "If you cannot find the answer in the retrieved cards, use your own knowledge to answer."
        )
        client = self.__build_http_client()
    
        model = init_chat_model("gpt-5.2", model_provider="openai", http_client=client)
    
        agent = create_agent(model, tools=[retrieve_context, TavilySearch()], system_prompt=system_prompt)
            
        messages = []
                
        if chat_history:
            for msg in chat_history:                
                role = "assistant" if msg.role in {"ai", "assistant"} else "user"
                messages.append({"role": role, "content": msg.content})
                
        
        messages.append({"role": "user", "content": query})    
        
        response = agent.invoke({"messages": messages})
        
        answer = response["messages"][-1].content
    
        return {
            "answer": answer          
        }

    def __build_http_client(self) -> httpx.Client:
        verify_ssl = os.getenv("OPENAI_VERIFY_SSL", "true").lower() not in {
            "0",
            "false",
            "no",
        }
        ca_bundle = os.getenv("OPENAI_CA_BUNDLE", "").strip()

        verify: bool | str = True
        if not verify_ssl:
            verify = False
        elif ca_bundle:
            verify = ca_bundle

        return httpx.Client(verify=verify, timeout=30.0)