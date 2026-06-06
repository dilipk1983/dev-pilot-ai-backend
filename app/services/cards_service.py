from sqlalchemy.orm import Session
from datetime import datetime
from app.dependencies import get_current_user_id
from app.stores.session import db_session
from fastapi import Depends, HTTPException
from app.schemas.cards import CardOut, CardCreate, CardUpdate
from app.models.cards import Card
from app.models.user import User


class CardsService:

    def __init__(self, 
                 db: Session = Depends(db_session.get_db), 
                 current_user_id: int = Depends(get_current_user_id)):
        self.db = db
        self.current_user_id = current_user_id

    def get_cards_for_user(self) -> list[CardOut]:
        cards = self.db.query(Card).filter(Card.created_by == self.current_user_id).all()
        return [
            CardOut(
                id=c.id,
                title=c.title,
                category=c.category,
                content=c.content,
                cardType=c.card_type,
                created=str(c.created) if c.created else None,
                modified=str(c.modified) if c.modified else None,
                created_by=c.created_by
            )
            for c in cards
        ]

    def add_card(self, 
                 card: CardCreate) -> CardOut:         
        user = self.db.query(User).filter(User.id == self.current_user_id).first()
        if not user:
            raise HTTPException(status_code=401, detail="User not found")

        db_card = Card(
            title=card.title,
            category=card.category,
            content=card.content,
            card_type=card.cardType,
            created_by=user.id
        )
        self.db.add(db_card)
        self.db.commit()
        self.db.refresh(db_card)
        return CardOut(
            id=db_card.id,
            title=db_card.title,
            category=db_card.category,
            content=db_card.content,
            cardType=db_card.card_type,
            created=str(db_card.created) if db_card.created else None,
            modified=str(db_card.modified) if db_card.modified else None,
            created_by=user.id
        )
    
    def update_card(self, 
                    card_id: int,  
                    card: CardUpdate):
        user = self.db.query(User).filter(User.id == self.current_user_id).first()
        if not user:
            raise HTTPException(status_code=401, detail="User not found")

        db_card = self.db.query(Card).filter(Card.id == card_id, Card.created_by == user.id).first()
        if not db_card:
            raise HTTPException(status_code=404, detail="Card not found")
        
        for key, value in card.dict(exclude_unset=True).items():
            if key == "cardType":
                setattr(db_card, "card_type", value)
            else:
                setattr(db_card, key, value)

        db_card.modified = datetime.utcnow()
        self.db.commit()
        self.db.refresh(db_card)
        return CardOut(
            id=db_card.id,
            title=db_card.title,
            category=db_card.category,
            content=db_card.content,
            cardType=db_card.card_type,
            created=str(db_card.created) if db_card.created else None,
            modified=str(db_card.modified) if db_card.modified else None,
            created_by=user.id
        )
    
    def delete_card(self, 
                    card_id: int):
        user = self.db.query(User).filter(User.id == self.current_user_id).first()
        if not user:
            raise HTTPException(status_code=401, detail="User not found")

        db_card = self.db.query(Card).filter(Card.id == card_id, Card.created_by == user.id).first()
        if not db_card:
            raise HTTPException(status_code=404, detail="Card not found")
        self.db.delete(db_card)
        self.db.commit()        
