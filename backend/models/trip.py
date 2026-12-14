from sqlalchemy import Column, Integer, String, Float, DateTime, Text, ForeignKey, JSON
from sqlalchemy.sql import func
from database import Base

class Trip(Base):
    __tablename__ = "trips"
    id                       = Column(Integer, primary_key=True)
    user_id                  = Column(Integer, ForeignKey("users.id"), nullable=True)
    destination              = Column(String, nullable=False)
    days                     = Column(Integer, nullable=False)
    budget                   = Column(Float, nullable=False)
    category                 = Column(String, nullable=False)
    daily_budget             = Column(Float, nullable=False)
    travel_season            = Column(String, nullable=False)
    reccomendation_transport = Column(String, nullable=False)
    travel_style             = Column(String, nullable=True)
    ai_recommendation        = Column(Text, nullable=True)
    sources                  = Column(JSON, nullable=True)  # details of the documents behind the plan
    created_at               = Column(DateTime, server_default=func.now())
