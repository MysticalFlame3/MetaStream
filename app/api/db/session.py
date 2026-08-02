from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.api.db.models import Base

SQLALCHEMY_DATABASE_URL = "sqlite:///./meta_leads.db"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base.metadata.create_all(bind=engine)
