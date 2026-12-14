"""
trip_service.py - trip rules, and the two ways a trip gets its itinerary:
copied from a chat reply, or generated for the form fields.
"""

import logging

from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy.orm import Session

from models.conversation import Message
from models.trip import Trip
from schemas.requests import TripFields
from services.bedrock_service import get_ai_recommendation
from services.conversation_service import get_owned_conversation, parse_trip_block
from services.grounding import (
    GROUNDING_RULES,
    distinct_sources,
    format_documents,
    safe_retrieve,
    source_details,
)

logger = logging.getLogger(__name__)

list_of_category = [
    "Backpacker",
    "Standard",
    "Luxury"
]

list_of_transportation = [
    "Bus",
    "Train",
    "Flight"
]

def get_list_of_category() -> list[str]:
    return list_of_category

def get_list_of_transportation() -> list[str]:
    return list_of_transportation

def get_trip_category(budget: float) -> str:
    if budget < 1000:
        return list_of_category[0]
    elif budget > 3000:
        return list_of_category[2]
    else:
        return list_of_category[1]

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
        return list_of_transportation[0]
    elif formatted_category == "standard":
        return list_of_transportation[1]
    else:
        return list_of_transportation[2]

def get_recommended_places(destination: str) -> list[str]:
    recommended_places = {
        "japan": ["Tokyo Tower", "Shibuya", "Mount Fuji"],
        "indonesia": ["Bali", "Yogyakarta", "Raja Ampat"],
        "singapore": ["Marina Bay Sands", "Gardens by the Bay", "Sentosa Island"],
        "korea": ["Namsan Tower", "Myeongdong", "Jeju Island"],
        "thailand": ["Grand Palace", "Wat Arun", "Phuket Beach"],
        "malaysia": ["Petronas Twin Towers", "Batu Caves", "Langkawi"],
        "france": ["Eiffel Tower", "Louvre Museum", "Palace of Versailles"],
        "usa": ["Statue of Liberty", "Central Park", "Grand Canyon"]
    }

    destination_key = destination.strip().lower()
    return recommended_places.get(destination_key, ["City Center", "Local Market", "Popular Landmark"])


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


def generate_itinerary(trip: Trip) -> None:
    """Fill in the trip's plan and its sources from the documents and the model."""
    passages = safe_retrieve(f"{trip.destination} travel guide and entry requirements")
    try:
        trip.ai_recommendation = get_ai_recommendation(
            destination=trip.destination,
            days=trip.days,
            budget=trip.budget,
            travel_style=trip.travel_style or trip.category,
            documents=format_documents(passages),
            rules=GROUNDING_RULES,
        )
    except Exception as exc:
        logger.error("Model call failed", exc_info=True)
        raise HTTPException(status_code=503, detail="The planner is unavailable. Please try again.") from exc
    trip.sources = source_details(distinct_sources(passages))
