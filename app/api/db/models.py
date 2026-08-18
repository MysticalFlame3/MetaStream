from sqlalchemy import Column, Integer, String, JSON, DateTime
from sqlalchemy.orm import declarative_base
import datetime

Base = declarative_base()

class Leads(Base):
    __tablename__ = "leads"

    id = Column(Integer, primary_key=True, index=True)
    # The requirement: leadgen_id must be a UNIQUE index
    leadgen_id = Column(String(255), unique=True, index=True, nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    
    # Store the actual lead details (Name, Email, Phone) here
    raw_lead_data = Column(JSON, nullable=False)
