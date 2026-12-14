"""A user's saved trips. Every route only ever touches the caller's own."""

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from database import get_db
from models.trip import Trip
from rate_limit import AI_RATE_LIMIT, account_key, limiter
from schemas.requests import BudgetUpdateRequest, TripFromMessageRequest, TripRequest
from services.auth_service import CurrentUser, get_current_user, get_owned_trip
from services.trip_service import (
    calculate_daily_budget,
    generate_itinerary,
    get_trip_category,
    new_trip,
    trip_from_message,
)

router = APIRouter(prefix="/api/v1/trips", tags=["trips"])


def _save(db: Session, trip: Trip) -> Trip:
    db.add(trip)
    db.commit()
    db.refresh(trip)
    return trip


@router.post("")
def create_trip(
    payload: TripRequest,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return _save(db, new_trip(current_user.id, payload))


@router.post("/from-message")
def create_trip_from_message(
    payload: TripFromMessageRequest,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Save exactly the plan the traveller saw in chat, with its sources."""
    return _save(db, trip_from_message(db, current_user.id, payload.message_id))


@router.get("")
def list_trips(current_user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.query(Trip).filter(Trip.user_id == current_user.id).all()


@router.get("/{trip_id}")
def get_trip(
    trip_id: int,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return get_owned_trip(trip_id, current_user.id, db)


@router.put("/{trip_id}")
def update_trip_budget(
    trip_id: int,
    payload: BudgetUpdateRequest,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    trip = get_owned_trip(trip_id, current_user.id, db)
    trip.budget = payload.budget
    trip.category = get_trip_category(payload.budget)
    trip.daily_budget = calculate_daily_budget(payload.budget, trip.days)
    return _save(db, trip)


@router.post("/{trip_id}/generate")
@limiter.limit(AI_RATE_LIMIT, key_func=account_key)
def generate_trip_recommendation(
    request: Request,
    trip_id: int,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    trip = get_owned_trip(trip_id, current_user.id, db)
    generate_itinerary(trip)
    return _save(db, trip)


@router.delete("/{trip_id}")
def delete_trip(
    trip_id: int,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    db.delete(get_owned_trip(trip_id, current_user.id, db))
    db.commit()
    return {"message": f"Trip with id {trip_id} has been deleted"}
