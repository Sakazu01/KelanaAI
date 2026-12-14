"""A user's saved trips. Every route only ever touches the caller's own."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from database import get_db
from models.trip import Trip
from schemas.requests import TripFromMessageRequest
from services.auth_service import CurrentUser, get_current_user, get_owned_trip
from services.trip_service import trip_from_message

router = APIRouter(prefix="/api/v1/trips", tags=["trips"])


def _save(db: Session, trip: Trip) -> Trip:
    db.add(trip)
    db.commit()
    db.refresh(trip)
    return trip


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


@router.delete("/{trip_id}")
def delete_trip(
    trip_id: int,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    db.delete(get_owned_trip(trip_id, current_user.id, db))
    db.commit()
    return {"message": f"Trip with id {trip_id} has been deleted"}
