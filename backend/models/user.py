from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.sql import func
from database import Base

class User(Base):
    __tablename__ = "users"
    id              = Column(Integer, primary_key=True)
    name            = Column(String, nullable=True)
    email           = Column(String, nullable=False, unique=True, index=True)
    hashed_password = Column(String, nullable=False)
    traveller_type  = Column(String(8), nullable=True)  # "foreign" | "domestic"
    created_at      = Column(DateTime, server_default=func.now())
