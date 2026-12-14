"""Public lookup lists. No sign-in needed."""

from fastapi import APIRouter

from services.trip_service import (
    get_list_of_category,
    get_list_of_transportation,
    get_recommended_places,
)

router = APIRouter(prefix="/api/v1", tags=["reference"])


@router.get("/recommendations")
def get_recommendations(destination: str):
    return get_recommended_places(destination)


@router.get("/transportations")
def get_all_transportations():
    return get_list_of_transportation()


@router.get("/trip-categories")
def get_all_trip_categories():
    return {"trip_categories": get_list_of_category()}
