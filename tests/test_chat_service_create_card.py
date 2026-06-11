import os
import unittest
from unittest.mock import patch

os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")

from sqlalchemy.orm import Session

from app.models.cards import Card
from app.models.user import User
from app.services.chat_service import ChatService
from app.stores.session import db_session


class ChatServiceCreateCardTests(unittest.TestCase):
    def setUp(self) -> None:
        db_session.Base.metadata.drop_all(bind=db_session.engine)
        db_session.Base.metadata.create_all(bind=db_session.engine)
        self.session = Session(bind=db_session.engine)

    def tearDown(self) -> None:
        self.session.close()
        db_session.Base.metadata.drop_all(bind=db_session.engine)

    def test_create_card_uses_existing_cards_service(self) -> None:
        user = User(name="Tester", username="tester", passwordHash="hash")
        self.session.add(user)
        self.session.commit()
        self.session.refresh(user)

        chat_service = ChatService(db=self.session, current_user_id=user.id, current_user_name="Tester")

        result = chat_service._ChatService__create_card("note", "personal", "My test card")

        self.assertIn("Card created", result)
        saved_card = self.session.query(Card).filter(Card.created_by == user.id).first()
        self.assertIsNotNone(saved_card)
        self.assertEqual(saved_card.title, "note")
        self.assertEqual(saved_card.category, "personal")
        self.assertEqual(saved_card.content, "My test card")

    def test_delete_card_finds_match_by_content(self) -> None:
        user = User(name="Tester", username="tester", passwordHash="hash")
        self.session.add(user)
        self.session.commit()
        self.session.refresh(user)

        self.session.add(
            Card(
                title="note",
                category="personal",
                content="Delete me by content",
                card_type="note",
                created_by=user.id,
            )
        )
        self.session.commit()

        chat_service = ChatService(db=self.session, current_user_id=user.id, current_user_name="Tester")

        result = chat_service._ChatService__delete_card("Delete me by content")

        self.assertIn("deleted successfully", result)
        saved_card = self.session.query(Card).filter(Card.created_by == user.id).first()
        self.assertIsNone(saved_card)

    def test_update_card_finds_match_by_content(self) -> None:
        user = User(name="Tester", username="tester", passwordHash="hash")
        self.session.add(user)
        self.session.commit()
        self.session.refresh(user)

        self.session.add(
            Card(
                title="note",
                category="personal",
                content="Original content",
                card_type="note",
                created_by=user.id,
            )
        )
        self.session.commit()

        chat_service = ChatService(db=self.session, current_user_id=user.id, current_user_name="Tester")

        result = chat_service._ChatService__update_card("Original content", content="Updated content")

        self.assertIn("updated successfully", result)
        saved_card = self.session.query(Card).filter(Card.created_by == user.id).first()
        self.assertIsNotNone(saved_card)
        self.assertEqual(saved_card.content, "Updated content")

    def test_sync_cards_uses_sync_service(self) -> None:
        user = User(name="Tester", username="tester", passwordHash="hash")
        self.session.add(user)
        self.session.commit()
        self.session.refresh(user)

        chat_service = ChatService(db=self.session, current_user_id=user.id, current_user_name="Tester")

        class DummySyncService:
            def __init__(self, *args, **kwargs):
                self.current_user_id = user.id
                self.current_user_name = "Tester"
                self.synced = False

            def sync_cards(self) -> None:
                self.synced = True

        with patch("app.services.chat_service.SyncService", DummySyncService):
            result = chat_service._ChatService__sync_cards()

        self.assertIn("synced successfully", result)

    def test_get_current_time_returns_timezone_value(self) -> None:
        user = User(name="Tester", username="tester", passwordHash="hash")
        self.session.add(user)
        self.session.commit()
        self.session.refresh(user)

        chat_service = ChatService(db=self.session, current_user_id=user.id, current_user_name="Tester")

        result = chat_service._ChatService__get_current_time("Europe/London")

        self.assertIn("Europe/London", result)


if __name__ == "__main__":
    unittest.main()
