from fastapi import APIRouter, Depends, status
from typing import List
from app.services.cards_service import CardsService
from app.schemas.cards import CardCreate, CardUpdate, CardOut

router = APIRouter(
    prefix="/api/cards",
    tags=["cards"],
    dependencies=[Depends(CardsService)]
)

@router.get("", response_model=List[CardOut])
def get_cards(cards_service: CardsService = Depends(CardsService)):
    return cards_service.get_cards_for_user()


@router.post("/add", response_model=CardOut)
def add_card(card: CardCreate, cards_service: CardsService = Depends(CardsService)):
    return cards_service.add_card(card)

@router.put("/update/{card_id}", response_model=CardOut)
def update_card( card_id: int, card: CardUpdate, cards_service: CardsService = Depends(CardsService)):
    return cards_service.update_card(card_id, card)
          

@router.delete("/delete/{card_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_card(card_id: int, cards_service: CardsService = Depends(CardsService)):
    return cards_service.delete_card(card_id)
   
