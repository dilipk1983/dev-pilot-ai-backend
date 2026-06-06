from sqlalchemy.orm import Session
from app.dependencies import get_current_user_id, get_current_user_name
from app.stores.session import db_session
from app.stores.vector_store import VectorStore
from app.services.cards_service import CardsService
from fastapi import Depends
from app.schemas.cards  import CardOut
from langchain_core.documents import Document


class SyncService:
    BASE_INDEX_PATH = "faiss_cards_index"
     
    def __init__(self, 
                 db: Session = Depends(db_session.get_db), 
                 current_user_id: int = Depends(get_current_user_id),
                 current_user_name: str = Depends(get_current_user_name),
                 cards_service: CardsService = Depends(CardsService)): 
        self.db = db
        self.current_user_id = current_user_id
        self.current_user_name = current_user_name
        self.cards_service = cards_service

    def sync_cards(self):
        cards: list[CardOut] = self.cards_service.get_cards_for_user()
        if not cards:
            return
        vector_store = VectorStore(index_path=self.__get_user_index_path())

        documents = [self.__build_document(card) for card in cards]
        ids = [str(card.id) for card in cards]

        if vector_store.initialize_if_empty(documents=documents, ids=ids):
            return

        docs_to_add: list[Document] = []
        ids_to_add: list[str] = []
        ids_to_delete: list[str] = []

        for card in cards:
            doc = self.__build_document(card)
            card_id = str(card.id)
            existing_doc = vector_store.get_document(card_id)

            if not isinstance(existing_doc, Document):
                docs_to_add.append(doc)
                ids_to_add.append(card_id)
                continue

            if not self.__is_same_owner(existing_doc, doc):
                continue

            if self.__is_modified(existing_doc, doc):
                ids_to_delete.append(card_id)
                docs_to_add.append(doc)
                ids_to_add.append(card_id)

        if ids_to_delete:
            vector_store.delete(ids=ids_to_delete)

        if docs_to_add:
            vector_store.add_documents(documents=docs_to_add, ids=ids_to_add)

        vector_store.save()

    def __get_user_index_path(self) -> str:
        return f"{self.BASE_INDEX_PATH}/user_{self.current_user_id}"

    def __build_document(self, card: CardOut) -> Document:
        text_to_embed = f"Title: {card.title}, Content: {card.content}"
        metadata = {
            "card_title": str(card.title),
            "card_id": str(card.id),
            "user_id": str(card.created_by),
            "user_name": str(self.current_user_name),
            "category": str(card.category),
            "card_type": str(card.cardType),
            "created": str(card.created),
            "modified": str(card.modified) if card.modified else "",
        }
        return Document(page_content=text_to_embed, metadata=metadata)

    def __is_same_owner(self, existing_doc: Document, incoming_doc: Document) -> bool:
        existing_user_id = str(existing_doc.metadata.get("user_id", ""))
        incoming_user_id = str(incoming_doc.metadata.get("user_id", ""))
        if existing_user_id != incoming_user_id:
            return False

        existing_user_name = str(existing_doc.metadata.get("user_name", ""))
        incoming_user_name = str(incoming_doc.metadata.get("user_name", ""))

        if incoming_user_name != self.current_user_name:
            return False

        if existing_user_name and existing_user_name != self.current_user_name:
            return False

        return True

    def __is_modified(self, existing_doc: Document, incoming_doc: Document) -> bool:
        existing_modified = str(existing_doc.metadata.get("modified", ""))
        incoming_modified = str(incoming_doc.metadata.get("modified", ""))
        return existing_modified != incoming_modified
