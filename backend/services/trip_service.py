"""
trip_service.py - trip rules: a saved trip is the plan the traveller saw in chat.
"""

from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy.orm import Session

from models.conversation import Message
from models.trip import Trip
from schemas.requests import TripFields
from services.conversation_service import get_owned_conversation
from services.grounding import source_details
from services.planner import parse_trip_block

CATEGORIES = ("Backpacker", "Standard", "Luxury")
TRANSPORT = ("Bus", "Train", "Flight")  # by category, in the same order

def get_trip_category(budget: float) -> str:
    if budget < 1000:
        return CATEGORIES[0]
    elif budget > 3000:
        return CATEGORIES[2]
    else:
        return CATEGORIES[1]

def get_travel_season(month: str) -> str:
    formatted_month = month.strip().lower()
    if formatted_month == "december":
        return "Peak Season"
    elif formatted_month == "june":
        return "Holiday Season"
    else:
        return "Regular Season"

def calculate_daily_budget(budget: float, days: int) -> float:
    if days <= 0:
        return 0.0
    return round(budget / days, 3)

def get_recommended_transportation(category: str) -> str:
    formatted_category = category.strip().lower()
    if formatted_category == "backpacker":
        return TRANSPORT[0]
    elif formatted_category == "standard":
        return TRANSPORT[1]
    else:
        return TRANSPORT[2]

def new_trip(user_id: int, fields: TripFields) -> Trip:
    """An unsaved trip with its derived values."""
    category = get_trip_category(fields.budget)
    return Trip(
        user_id                 =user_id,
        destination             =fields.destination,
        days                    =fields.days,
        budget                  =fields.budget,
        category                =category,
        daily_budget            =calculate_daily_budget(fields.budget, fields.days),
        travel_season           =get_travel_season(fields.travel_month),
        reccomendation_transport=get_recommended_transportation(category),
        travel_style            =fields.travel_style,
    )


def trip_from_message(db: Session, user_id: int, message_id: int) -> Trip:
    """An unsaved trip holding exactly the plan the traveller saw in chat. No model call."""
    message = db.get(Message, message_id)
    if message is None:
        raise HTTPException(status_code=404, detail="Message not found")
    get_owned_conversation(message.conversation_id, user_id, db)

    block, plan = parse_trip_block(message.content)
    if message.role != "assistant" or block is None:
        raise HTTPException(status_code=422, detail="This message has no trip to save")
    try:
        fields = TripFields.model_validate(block)
    except ValidationError as exc:
        raise HTTPException(status_code=422, detail="The trip details are invalid") from exc

    trip = new_trip(user_id, fields)
    trip.ai_recommendation = plan
    trip.sources = source_details(message.sources)
    return trip
