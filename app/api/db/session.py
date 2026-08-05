from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.api.db.models import Base

SQLALCHEMY_DATABASE_URL = "mysql+pymysql://root:password@localhost:3306/meta_leads_db"

engine = create_engine(SQLALCHEMY_DATABASE_URL)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base.metadata.create_all(bind=engine)
