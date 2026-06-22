from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, Float, Boolean, LargeBinary
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
import os

Base = declarative_base()

class SignData(Base):
    __tablename__ = "sign_data"
    
    id = Column(Integer, primary_key=True, index=True)
    sign_name = Column(String(100), nullable=False, index=True)
    language = Column(String(10), default="ASL")  # ASL, ISL, etc.
    confidence_score = Column(Float, default=0.0)
    hand_landmarks = Column(Text)  # JSON string of MediaPipe landmarks
    image_path = Column(String(500))
    image_data = Column(LargeBinary)  # Store image as binary
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    is_verified = Column(Boolean, default=False)
    user_feedback = Column(Text)  # User corrections/feedback

class UserSession(Base):
    __tablename__ = "user_sessions"
    
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String(100), unique=True, index=True)
    start_time = Column(DateTime, default=datetime.utcnow)
    end_time = Column(DateTime)
    total_signs_recognized = Column(Integer, default=0)
    accuracy_score = Column(Float, default=0.0)
    language_preference = Column(String(10), default="ASL")

class ModelPerformance(Base):
    __tablename__ = "model_performance"
    
    id = Column(Integer, primary_key=True, index=True)
    model_version = Column(String(50), nullable=False)
    accuracy = Column(Float, nullable=False)
    precision = Column(Float)
    recall = Column(Float)
    f1_score = Column(Float)
    test_date = Column(DateTime, default=datetime.utcnow)
    dataset_size = Column(Integer)
    notes = Column(Text)

# Database setup
DATABASE_URL = "sqlite:///./signspeak.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def create_tables():
    Base.metadata.create_all(bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


