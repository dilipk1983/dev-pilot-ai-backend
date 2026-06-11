import logging

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.schemas.cards import CardCreate, CardUpdate
from app.services.cards_service import CardsService
from app.services.sync_service import SyncService
from app.stores.vector_store import VectorStore

logger = logging.getLogger(__name__)


class ChatCardTools:
    BASE_INDEX_PATH = "faiss_cards_index"

    def __init__(
        self,
        db: Session,
        current_user_id: int,
        current_user_name: str,
        sync_service_cls=SyncService,
    ):
        self.db = db
        self.current_user_id = current_user_id
        self.current_user_name = current_user_name
        self.sync_service_cls = sync_service_cls

    def retrieve_context(self, query: str) -> str:
        """Retrieve relevant user data from the vector store to help answer user queries."""
        vector_store = VectorStore(index_path=self.__get_user_index_path())

        retrieved_docs = vector_store.similarity_search(query, k=10)

        if not retrieved_docs:
            return "No synced card context found for this user."

        serialized = "\n\n".join(
            (f"Source: {doc.metadata.get('card_title', '')}\n\nContent: {doc.page_content}")
            for doc in retrieved_docs
        )

        return serialized

    def delete_card(self, search_text: str) -> str:
        """Delete a user card by matching the provided text against card content."""
        normalized_search_text = (search_text or "").strip()
        if not normalized_search_text:
            return "Search text is required to delete a card."

        try:
            cards_service = CardsService(db=self.db, current_user_id=self.current_user_id)
            user_cards = cards_service.get_cards_for_user()
            matching_card = next(
                (
                    card
                    for card in user_cards
                    if normalized_search_text.lower() in (card.content or "").lower()
                    or normalized_search_text.lower() in (card.title or "").lower()
                ),
                None,
            )

            if not matching_card:
                return "No matching card found to delete."

            cards_service.delete_card(matching_card.id)
        except HTTPException as exc:
            return f"Unable to delete card: {exc.detail}"
        except Exception as exc:
            logger.exception(
                "Failed to delete card via chat tool",
                extra={"user_id": self.current_user_id, "search_text": normalized_search_text},
            )
            return "Unable to delete card due to a server error."

        return f"Card '{matching_card.title}' deleted successfully."

    def update_card(
        self,
        search_text: str,
        title: str | None = None,
        category: str | None = None,
        content: str | None = None,
        card_type: str | None = None,
    ) -> str:
        """Update a user card by matching the provided text against card content or title."""
        normalized_search_text = (search_text or "").strip()
        if not normalized_search_text:
            return "Search text is required to update a card."

        update_fields: dict[str, str] = {}
        if title is not None:
            normalized_title = (title or "").strip()
            if normalized_title:
                update_fields["title"] = normalized_title
        if category is not None:
            normalized_category = (category or "").strip()
            if normalized_category:
                update_fields["category"] = normalized_category
        if content is not None:
            normalized_content = (content or "").strip()
            if normalized_content:
                update_fields["content"] = normalized_content
        if card_type is not None:
            normalized_card_type = (card_type or "").strip()
            if normalized_card_type:
                update_fields["cardType"] = normalized_card_type

        if not update_fields:
            return "No update fields were provided."

        try:
            cards_service = CardsService(db=self.db, current_user_id=self.current_user_id)
            user_cards = cards_service.get_cards_for_user()
            matching_card = next(
                (
                    card
                    for card in user_cards
                    if normalized_search_text.lower() in (card.content or "").lower()
                    or normalized_search_text.lower() in (card.title or "").lower()
                ),
                None,
            )

            if not matching_card:
                return "No matching card found to update."

            cards_service.update_card(matching_card.id, CardUpdate(**update_fields))
        except HTTPException as exc:
            return f"Unable to update card: {exc.detail}"
        except Exception as exc:
            logger.exception(
                "Failed to update card via chat tool",
                extra={"user_id": self.current_user_id, "search_text": normalized_search_text},
            )
            return "Unable to update card due to a server error."

        return f"Card '{matching_card.title}' updated successfully."

    def create_card(self, type: str, category: str, content: str) -> str:
        """Create a new user card using the existing cards service."""
        normalized_type = (type or "note").strip() or "note"
        normalized_category = (category or "general").strip() or "general"
        normalized_content = (content or "").strip()

        if not normalized_content:
            return "Card content is required."

        try:
            cards_service = CardsService(db=self.db, current_user_id=self.current_user_id)
            created_card = cards_service.add_card(
                CardCreate(
                    title=normalized_type,
                    category=normalized_category,
                    content=normalized_content,
                    cardType=normalized_type,
                )
            )
        except HTTPException as exc:
            return f"Unable to create card: {exc.detail}"
        except Exception as exc:
            logger.exception(
                "Failed to create card via chat tool",
                extra={"user_id": self.current_user_id, "card_type": normalized_type},
            )
            return "Unable to create card due to a server error."

        return f"Card created successfully with id {created_card.id} and title '{created_card.title}'."

    def sync_cards(self) -> str:
        """Sync the current user's cards using the existing sync service."""
        try:
            cards_service = CardsService(db=self.db, current_user_id=self.current_user_id)
            sync_service = self.sync_service_cls(
                db=self.db,
                current_user_id=self.current_user_id,
                current_user_name=self.current_user_name,
                cards_service=cards_service,
            )
            sync_service.sync_cards()
        except Exception as exc:
            logger.exception(
                "Failed to sync cards via chat tool",
                extra={"user_id": self.current_user_id},
            )
            return f"Unable to sync cards: {exc}"

        return "Cards synced successfully."

    def __get_user_index_path(self) -> str:
        return f"{self.BASE_INDEX_PATH}/user_{self.current_user_id}"
