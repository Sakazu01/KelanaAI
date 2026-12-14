"""Sign up, log in, and the signed-in user."""

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from database import get_db
from models.user import User
from rate_limit import limiter
from schemas.requests import LoginRequest, ProfileUpdateRequest, RegisterRequest
from services.auth_service import CurrentUser, get_current_user, login_user, register_user

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


@router.post("/register", status_code=201)
@limiter.limit("5/minute")
def register(request: Request, payload: RegisterRequest, db: Session = Depends(get_db)):
    try:
        user = register_user(db, payload.name, payload.email, payload.password)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    return {"id": user.id, "name": user.name, "email": user.email, "created_at": user.created_at}


@router.post("/login")
@limiter.limit("10/minute")
def login(request: Request, payload: LoginRequest, db: Session = Depends(get_db)):
    try:
        return login_user(db, payload.email, payload.password)
    except ValueError as exc:
        raise HTTPException(status_code=401, detail=str(exc))


@router.get("/me")
def me(current_user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    return {
        "id": current_user.id,
        "name": current_user.name,
        "email": current_user.email,
        "traveller_type": current_user.traveller_type,
        "created_at": db.query(User.created_at).filter(User.id == current_user.id).scalar(),
    }


@router.patch("/me")
def update_me(
    payload: ProfileUpdateRequest,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    db.query(User).filter(User.id == current_user.id).update({User.traveller_type: payload.traveller_type})
    db.commit()
    return {"traveller_type": payload.traveller_type}
