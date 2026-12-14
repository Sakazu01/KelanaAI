"""Request bodies. Every limit on user input lives here."""

from pydantic import BaseModel, ConfigDict, Field, field_validator

MAX_MESSAGE_CHARS = 2000
MAX_TRIP_DAYS = 14
BCRYPT_MAX_BYTES = 72


class RegisterRequest(BaseModel):
    name: str = Field(max_length=100)
    email: str = Field(max_length=254)
    password: str = Field(min_length=8, max_length=BCRYPT_MAX_BYTES)

    @field_validator("email")
    @classmethod
    def email_looks_valid(cls, v: str) -> str:
        if "@" not in v or "." not in v.split("@")[-1]:
            raise ValueError("Invalid email address")
        return v.strip().lower()

    @field_validator("password")
    @classmethod
    def password_fits_bcrypt(cls, v: str) -> str:
        if len(v.encode()) > BCRYPT_MAX_BYTES:
            raise ValueError(f"Password is longer than {BCRYPT_MAX_BYTES} bytes")
        return v


class LoginRequest(BaseModel):
    email: str = Field(max_length=254)
    password: str = Field(max_length=1000)


class TripFields(BaseModel):
    """The facts a trip is built from, whether typed in the form or agreed in chat."""

    model_config = ConfigDict(str_strip_whitespace=True)

    destination: str = Field(min_length=1, max_length=100)
    days: int = Field(ge=1, le=MAX_TRIP_DAYS)
    budget: float = Field(gt=0, le=1_000_000)
    travel_style: str = Field(min_length=1, max_length=30)
    travel_month: str = Field(default="", max_length=20)


class TripRequest(TripFields):
    currency: str = Field(max_length=3)


class TripFromMessageRequest(BaseModel):
    message_id: int


class BudgetUpdateRequest(BaseModel):
    budget: float = Field(gt=0, le=1_000_000)


class ConversationCreateRequest(BaseModel):
    title: str | None = Field(default=None, max_length=200)


class MessageRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    content: str = Field(min_length=1, max_length=MAX_MESSAGE_CHARS)
