import uuid
from sqlalchemy import Column, String, Date, Float, Boolean, DateTime, ForeignKey, JSON, Integer, Text
from sqlalchemy.orm import relationship
from datetime import datetime
from backend.app.database import Base

def generate_uuid():
    return str(uuid.uuid4())

class User(Base):
    __tablename__ = "users"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    full_name = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    children = relationship("Child", back_populates="parent", cascade="all, delete-orphan")


class Child(Base):
    __tablename__ = "children"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    parent_id = Column(String, ForeignKey("users.id"), nullable=False)
    name = Column(String, nullable=False)
    date_of_birth = Column(Date, nullable=False)
    gender = Column(String, nullable=True)
    allergy_profile = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    parent = relationship("User", back_populates="children")
    sessions = relationship("ChatSession", back_populates="child", cascade="all, delete-orphan")
    health_records = relationship("HealthRecord", back_populates="child", cascade="all, delete-orphan")
    growth_metrics = relationship("GrowthMetric", back_populates="child", cascade="all, delete-orphan")
    planner_activities = relationship("DailyPlanner", back_populates="child", cascade="all, delete-orphan")
    sleep_logs = relationship("SleepLog", back_populates="child", cascade="all, delete-orphan")
    alerts = relationship("AuraAlert", back_populates="child", cascade="all, delete-orphan")


class ChatSession(Base):
    __tablename__ = "chat_sessions"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    child_id = Column(String, ForeignKey("children.id"), nullable=False)
    title = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    child = relationship("Child", back_populates="sessions")
    messages = relationship("ChatMessage", back_populates="session", cascade="all, delete-orphan")


class ChatMessage(Base):
    __tablename__ = "chat_messages"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    session_id = Column(String, ForeignKey("chat_sessions.id"), nullable=False)
    sender_role = Column(String, nullable=False)  # 'parent' or 'agent'
    content = Column(String, nullable=False)
    agent_metadata = Column(JSON, nullable=True)   # Shows which agent executed the query
    created_at = Column(DateTime, default=datetime.utcnow)
    
    session = relationship("ChatSession", back_populates="messages")


class HealthRecord(Base):
    __tablename__ = "health_records"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    child_id = Column(String, ForeignKey("children.id"), nullable=False)
    record_type = Column(String, nullable=False)  # 'symptom', 'medication', 'vaccination'
    data = Column(JSON, nullable=False)           # Details like dosage, symptoms, etc.
    recorded_at = Column(DateTime, default=datetime.utcnow)
    
    child = relationship("Child", back_populates="health_records")


class GrowthMetric(Base):
    __tablename__ = "growth_metrics"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    child_id = Column(String, ForeignKey("children.id"), nullable=False)
    height_cm = Column(Float, nullable=False)
    weight_kg = Column(Float, nullable=False)
    recorded_date = Column(Date, default=datetime.utcnow().date)
    
    child = relationship("Child", back_populates="growth_metrics")


class DailyPlanner(Base):
    __tablename__ = "daily_planners"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    child_id = Column(String, ForeignKey("children.id"), nullable=False)
    activity_name = Column(String, nullable=False)
    time_slot = Column(String, nullable=False)     # e.g., '09:00 AM', '12:00 PM'
    completed = Column(Boolean, default=False)
    planner_date = Column(Date, default=datetime.utcnow().date)
    
    child = relationship("Child", back_populates="planner_activities")


class SleepLog(Base):
    __tablename__ = "sleep_logs"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    child_id = Column(String, ForeignKey("children.id"), nullable=False)
    sleep_start = Column(DateTime, nullable=False)      # e.g. 2025-06-22 21:00
    sleep_end = Column(DateTime, nullable=False)        # e.g. 2025-06-23 06:30
    duration_hours = Column(Float, nullable=False)      # computed float
    quality = Column(String, nullable=True)             # 'good', 'fair', 'poor'
    notes = Column(Text, nullable=True)
    logged_at = Column(DateTime, default=datetime.utcnow)
    
    child = relationship("Child", back_populates="sleep_logs")


class AuraAlert(Base):
    __tablename__ = "aura_alerts"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    child_id = Column(String, ForeignKey("children.id"), nullable=False)
    alert_type = Column(String, nullable=False)         # 'sleep', 'growth', 'vaccination', 'nutrition', 'symptom'
    severity = Column(String, nullable=False)           # 'info', 'warning', 'critical'
    title = Column(String, nullable=False)
    message = Column(Text, nullable=False)              # AI-generated warm message
    is_read = Column(Boolean, default=False)
    generated_at = Column(DateTime, default=datetime.utcnow)
    
    child = relationship("Child", back_populates="alerts")
