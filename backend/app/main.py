import os
import sys
import json
import asyncio
import jwt
from datetime import datetime, timedelta
from typing import List, Optional
from contextlib import asynccontextmanager

from fastapi import FastAPI, Depends, HTTPException, status, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, EmailStr
import bcrypt
from sqlalchemy.orm import Session

from backend.app.config import settings
from backend.app.database import get_db, init_db
from backend.app import models
from backend.app.mcp.client import mcp_client
from backend.app.agents.orchestrator import workflow
from backend.app.agents.memory import get_child_context_summary
from backend.app.agents.scheduler import start_autonomous_scheduler, stop_autonomous_scheduler, trigger_manual_scan

from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

import logging

# Configure logging to print to standard output so it shows in uvicorn console logs
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    stream=sys.stdout
)

# =====================================================================
# Lifespan Event Handling (Starts the MCP Client)
# =====================================================================
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize SQLite/PostgreSQL Database tables
    init_db()
    # Start the sub-process MCP Server and client connection
    await mcp_client.start()
    # Start the Autonomous Pattern Detection Scheduler (every 6 hours)
    start_autonomous_scheduler(interval_hours=6)
    yield
    # Clean up scheduler and subprocesses on shutdown
    stop_autonomous_scheduler()
    await mcp_client.stop()

# Initialize FastAPI App
app = FastAPI(
    title=settings.PROJECT_NAME,
    lifespan=lifespan
)

# Enable CORS for Next.js Frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Adjust in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# JWT / Cryptography Configuration
def hash_password(password: str) -> str:
    pw_bytes = password.encode("utf-8")
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(pw_bytes, salt).decode("utf-8")

def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        pw_bytes = plain_password.encode("utf-8")
        hashed_bytes = hashed_password.encode("utf-8")
        return bcrypt.checkpw(pw_bytes, hashed_bytes)
    except Exception:
        return False

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm="HS256")

# =====================================================================
# Pydantic Schemas
# =====================================================================
class UserSignup(BaseModel):
    email: EmailStr
    password: str
    full_name: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str
    user: dict

class ChildCreate(BaseModel):
    name: str
    date_of_birth: str  # YYYY-MM-DD
    gender: Optional[str] = None
    allergy_profile: Optional[str] = None

class GrowthMetricCreate(BaseModel):
    height_cm: float
    weight_kg: float

class HealthRecordCreate(BaseModel):
    record_type: str  # 'symptom', 'medication', 'vaccination'
    data: dict

class DailyPlannerCreate(BaseModel):
    activity_name: str
    time_slot: str

class ChatSessionCreate(BaseModel):
    child_id: str
    title: str

class MessageSend(BaseModel):
    message: str

class SleepLogCreate(BaseModel):
    sleep_start: str   # ISO datetime e.g. "2025-06-22T21:00:00"
    sleep_end: str     # ISO datetime e.g. "2025-06-23T06:30:00"
    quality: Optional[str] = None   # 'good', 'fair', 'poor'
    notes: Optional[str] = None

# =====================================================================
# Auth Middleware
# =====================================================================
def get_current_user(token: str = Query(..., description="JWT Token"), db: Session = Depends(get_db)) -> models.User:
    """Dependency to retrieve the logged-in user from query parameter or header."""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
        email: str = payload.get("sub")
        if email is None:
            raise credentials_exception
    except Exception:
        raise credentials_exception
        
    user = db.query(models.User).filter(models.User.email == email).first()
    if user is None:
        raise credentials_exception
    return user

# Helper to verify token in authorization header (Alternative)
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
security = HTTPBearer(auto_error=False)

def get_current_user_header(credentials: Optional[HTTPAuthorizationCredentials] = Depends(security), db: Session = Depends(get_db)) -> models.User:
    if not credentials:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authorization header missing")
    token = credentials.credentials
    return get_current_user(token, db)

# =====================================================================
# REST Endpoints
# =====================================================================

@app.post("/api/v1/auth/signup", response_model=dict)
def signup(user_data: UserSignup, db: Session = Depends(get_db)):
    db_user = db.query(models.User).filter(models.User.email == user_data.email).first()
    if db_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    new_user = models.User(
        email=user_data.email,
        hashed_password=hash_password(user_data.password),
        full_name=user_data.full_name
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    
    # Auto create a child profile for testing ease
    new_child = models.Child(
        parent_id=new_user.id,
        name="Sophia",
        date_of_birth=datetime.strptime("2023-06-15", "%Y-%m-%d").date(),
        gender="Female",
        allergy_profile="Peanuts"
    )
    db.add(new_child)
    db.flush()  # Populate new_child.id
    
    # Add initial milestones
    db.add(models.GrowthMetric(child_id=new_child.id, height_cm=92.5, weight_kg=13.8))
    
    # Add daily plan routine
    routines = [
        {"activity": "Morning Milk & Oats", "time": "08:00 AM"},
        {"activity": "Puzzle play (Cognitive activity)", "time": "10:30 AM"},
        {"activity": "Healthy lunch & fruit juice", "time": "01:00 PM"},
        {"activity": "Afternoon Sleep routine", "time": "02:30 PM"},
        {"activity": "Outdoor sandbox playtime", "time": "05:00 PM"},
    ]
    for r in routines:
        db.add(models.DailyPlanner(
            child_id=new_child.id,
            activity_name=r["activity"],
            time_slot=r["time"],
            completed=False
        ))
    db.commit()
    
    return {"message": "User registered successfully", "user_id": new_user.id}


@app.post("/api/v1/auth/login", response_model=Token)
def login(login_data: UserLogin, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.email == login_data.email).first()
    if not user or not verify_password(login_data.password, user.hashed_password):
        raise HTTPException(status_code=400, detail="Invalid email or password")
    
    access_token = create_access_token(data={"sub": user.email})
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": {"id": user.id, "email": user.email, "full_name": user.full_name}
    }


# --- CHILD PROFILE ---
@app.post("/api/v1/child")
def create_child(child: ChildCreate, current_user: models.User = Depends(get_current_user_header), db: Session = Depends(get_db)):
    dob = datetime.strptime(child.date_of_birth, "%Y-%m-%d").date()
    db_child = models.Child(
        parent_id=current_user.id,
        name=child.name,
        date_of_birth=dob,
        gender=child.gender,
        allergy_profile=child.allergy_profile
    )
    db.add(db_child)
    db.commit()
    db.refresh(db_child)
    return db_child

@app.get("/api/v1/child")
def get_children(current_user: models.User = Depends(get_current_user_header), db: Session = Depends(get_db)):
    return db.query(models.Child).filter(models.Child.parent_id == current_user.id).all()


# --- GROWTH LOGS ---
@app.post("/api/v1/child/{child_id}/growth")
def log_growth(child_id: str, metric: GrowthMetricCreate, current_user: models.User = Depends(get_current_user_header), db: Session = Depends(get_db)):
    # Verify child belongs to parent
    child = db.query(models.Child).filter(models.Child.id == child_id, models.Child.parent_id == current_user.id).first()
    if not child:
        raise HTTPException(status_code=404, detail="Child not found")
        
    db_metric = models.GrowthMetric(
        child_id=child_id,
        height_cm=metric.height_cm,
        weight_kg=metric.weight_kg
    )
    db.add(db_metric)
    db.commit()
    db.refresh(db_metric)
    return db_metric

@app.get("/api/v1/child/{child_id}/growth")
def get_growth(child_id: str, current_user: models.User = Depends(get_current_user_header), db: Session = Depends(get_db)):
    child = db.query(models.Child).filter(models.Child.id == child_id, models.Child.parent_id == current_user.id).first()
    if not child:
        raise HTTPException(status_code=404, detail="Child not found")
    return db.query(models.GrowthMetric).filter(models.GrowthMetric.child_id == child_id).order_by(models.GrowthMetric.recorded_date.asc()).all()


# --- HEALTH RECORDS ---
@app.post("/api/v1/child/{child_id}/health")
def log_health(child_id: str, record: HealthRecordCreate, current_user: models.User = Depends(get_current_user_header), db: Session = Depends(get_db)):
    child = db.query(models.Child).filter(models.Child.id == child_id, models.Child.parent_id == current_user.id).first()
    if not child:
        raise HTTPException(status_code=404, detail="Child not found")
        
    db_record = models.HealthRecord(
        child_id=child_id,
        record_type=record.record_type,
        data=record.data
    )
    db.add(db_record)
    db.commit()
    db.refresh(db_record)
    return db_record

@app.get("/api/v1/child/{child_id}/health")
def get_health(child_id: str, current_user: models.User = Depends(get_current_user_header), db: Session = Depends(get_db)):
    child = db.query(models.Child).filter(models.Child.id == child_id, models.Child.parent_id == current_user.id).first()
    if not child:
        raise HTTPException(status_code=404, detail="Child not found")
    return db.query(models.HealthRecord).filter(models.HealthRecord.child_id == child_id).order_by(models.HealthRecord.recorded_at.desc()).all()


# --- DAILY PLANNER ---
@app.get("/api/v1/child/{child_id}/planner")
def get_planner(child_id: str, current_user: models.User = Depends(get_current_user_header), db: Session = Depends(get_db)):
    child = db.query(models.Child).filter(models.Child.id == child_id, models.Child.parent_id == current_user.id).first()
    if not child:
        raise HTTPException(status_code=404, detail="Child not found")
    return db.query(models.DailyPlanner).filter(models.DailyPlanner.child_id == child_id).order_by(models.DailyPlanner.time_slot.asc()).all()

@app.post("/api/v1/child/{child_id}/planner")
def create_planner_item(child_id: str, item: DailyPlannerCreate, current_user: models.User = Depends(get_current_user_header), db: Session = Depends(get_db)):
    child = db.query(models.Child).filter(models.Child.id == child_id, models.Child.parent_id == current_user.id).first()
    if not child:
        raise HTTPException(status_code=404, detail="Child not found")
        
    db_item = models.DailyPlanner(
        child_id=child_id,
        activity_name=item.activity_name,
        time_slot=item.time_slot,
        completed=False
    )
    db.add(db_item)
    db.commit()
    db.refresh(db_item)
    return db_item

@app.put("/api/v1/child/{child_id}/planner/{item_id}/toggle")
def toggle_planner_item(child_id: str, item_id: str, current_user: models.User = Depends(get_current_user_header), db: Session = Depends(get_db)):
    child = db.query(models.Child).filter(models.Child.id == child_id, models.Child.parent_id == current_user.id).first()
    if not child:
        raise HTTPException(status_code=404, detail="Child not found")
        
    db_item = db.query(models.DailyPlanner).filter(models.DailyPlanner.id == item_id, models.DailyPlanner.child_id == child_id).first()
    if not db_item:
        raise HTTPException(status_code=404, detail="Planner item not found")
        
    db_item.completed = not db_item.completed
    db.commit()
    db.refresh(db_item)
    return db_item


# --- SLEEP TRACKING ---
@app.post("/api/v1/child/{child_id}/sleep")
def log_sleep(child_id: str, data: SleepLogCreate, current_user: models.User = Depends(get_current_user_header), db: Session = Depends(get_db)):
    child = db.query(models.Child).filter(models.Child.id == child_id, models.Child.parent_id == current_user.id).first()
    if not child:
        raise HTTPException(status_code=404, detail="Child not found")
    
    sleep_start = datetime.fromisoformat(data.sleep_start)
    sleep_end = datetime.fromisoformat(data.sleep_end)
    duration_hours = (sleep_end - sleep_start).total_seconds() / 3600
    
    if duration_hours <= 0:
        raise HTTPException(status_code=400, detail="Sleep end must be after sleep start")
    
    db_log = models.SleepLog(
        child_id=child_id,
        sleep_start=sleep_start,
        sleep_end=sleep_end,
        duration_hours=round(duration_hours, 2),
        quality=data.quality,
        notes=data.notes
    )
    db.add(db_log)
    db.commit()
    db.refresh(db_log)
    return db_log

@app.get("/api/v1/child/{child_id}/sleep")
def get_sleep_logs(child_id: str, current_user: models.User = Depends(get_current_user_header), db: Session = Depends(get_db)):
    child = db.query(models.Child).filter(models.Child.id == child_id, models.Child.parent_id == current_user.id).first()
    if not child:
        raise HTTPException(status_code=404, detail="Child not found")
    return db.query(models.SleepLog).filter(models.SleepLog.child_id == child_id).order_by(models.SleepLog.sleep_start.desc()).limit(14).all()


# --- AUTONOMOUS ALERTS ---
@app.get("/api/v1/child/{child_id}/alerts")
def get_alerts(child_id: str, current_user: models.User = Depends(get_current_user_header), db: Session = Depends(get_db)):
    child = db.query(models.Child).filter(models.Child.id == child_id, models.Child.parent_id == current_user.id).first()
    if not child:
        raise HTTPException(status_code=404, detail="Child not found")
    return db.query(models.AuraAlert).filter(models.AuraAlert.child_id == child_id).order_by(models.AuraAlert.generated_at.desc()).limit(50).all()

@app.put("/api/v1/child/{child_id}/alerts/{alert_id}/read")
def mark_alert_read(child_id: str, alert_id: str, current_user: models.User = Depends(get_current_user_header), db: Session = Depends(get_db)):
    child = db.query(models.Child).filter(models.Child.id == child_id, models.Child.parent_id == current_user.id).first()
    if not child:
        raise HTTPException(status_code=404, detail="Child not found")
    
    alert = db.query(models.AuraAlert).filter(models.AuraAlert.id == alert_id, models.AuraAlert.child_id == child_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    
    alert.is_read = True
    db.commit()
    db.refresh(alert)
    return alert

@app.put("/api/v1/child/{child_id}/alerts/read-all")
def mark_all_alerts_read(child_id: str, current_user: models.User = Depends(get_current_user_header), db: Session = Depends(get_db)):
    child = db.query(models.Child).filter(models.Child.id == child_id, models.Child.parent_id == current_user.id).first()
    if not child:
        raise HTTPException(status_code=404, detail="Child not found")
    
    db.query(models.AuraAlert).filter(
        models.AuraAlert.child_id == child_id,
        models.AuraAlert.is_read == False
    ).update({"is_read": True})
    db.commit()
    return {"message": "All alerts marked as read"}

@app.post("/api/v1/autonomous/scan")
async def trigger_scan(current_user: models.User = Depends(get_current_user_header)):
    """Manually trigger the autonomous pattern detection scan."""
    total_alerts = await trigger_manual_scan()
    return {"message": f"Autonomous scan completed. {total_alerts} new alert(s) generated.", "alerts_generated": total_alerts}


# --- CHAT WORKSPACE & SESSIONS ---
@app.get("/api/v1/chat/sessions")
def get_sessions(child_id: str, current_user: models.User = Depends(get_current_user_header), db: Session = Depends(get_db)):
    # Verify child belongs to parent
    child = db.query(models.Child).filter(models.Child.id == child_id, models.Child.parent_id == current_user.id).first()
    if not child:
        raise HTTPException(status_code=404, detail="Child not found")
    return db.query(models.ChatSession).filter(models.ChatSession.child_id == child_id).order_by(models.ChatSession.created_at.desc()).all()

@app.post("/api/v1/chat/sessions")
def create_session(data: ChatSessionCreate, current_user: models.User = Depends(get_current_user_header), db: Session = Depends(get_db)):
    child = db.query(models.Child).filter(models.Child.id == data.child_id, models.Child.parent_id == current_user.id).first()
    if not child:
        raise HTTPException(status_code=404, detail="Child not found")
        
    db_session = models.ChatSession(
        child_id=data.child_id,
        title=data.title
    )
    db.add(db_session)
    db.commit()
    db.refresh(db_session)
    return db_session

@app.get("/api/v1/chat/sessions/{session_id}/messages")
def get_messages(session_id: str, current_user: models.User = Depends(get_current_user_header), db: Session = Depends(get_db)):
    # Verify session belongs to child which belongs to parent
    db_session = db.query(models.ChatSession).filter(models.ChatSession.id == session_id).first()
    if not db_session or db_session.child.parent_id != current_user.id:
        raise HTTPException(status_code=404, detail="Chat Session not found")
        
    return db.query(models.ChatMessage).filter(models.ChatMessage.session_id == session_id).order_by(models.ChatMessage.created_at.asc()).all()


# =====================================================================
# REAL-TIME AGENT EVENT STREAMING (SSE ENDPOINT)
# =====================================================================
@app.get("/api/v1/chat/sessions/{session_id}/stream")
async def stream_chat(
    session_id: str,
    message: str = Query(..., description="Parent message to send"),
    token: str = Query(..., description="JWT Auth Token"),
    db: Session = Depends(get_db)
):
    """
    Executes the ADK workflow graph, yields reasoning steps, invoked tools,
    and streams the final compiled response as Server-Sent Events (SSE).
    """
    # 1. Authenticate user
    try:
        user = get_current_user(token, db)
    except HTTPException:
        async def auth_error():
            yield "event: error\ndata: Unauthorized access token\n\n"
        return StreamingResponse(auth_error(), media_type="text/event-stream")

    # 2. Verify Session belongs to User
    db_session = db.query(models.ChatSession).filter(models.ChatSession.id == session_id).first()
    if not db_session or db_session.child.parent_id != user.id:
        async def session_error():
            yield "event: error\ndata: Chat session not found or permission denied\n\n"
        return StreamingResponse(session_error(), media_type="text/event-stream")

    # 3. Log user message to relational DB
    user_msg = models.ChatMessage(
        session_id=session_id,
        sender_role="parent",
        content=message
    )
    db.add(user_msg)
    db.commit()

    # 4. Set up session service and runner for ADK
    # We use InMemorySessionService locally since history is already persisted in SQLite/Postgres
    session_service = InMemorySessionService()
    # Workflow is a BaseNode, not a BaseAgent — must use node= param
    runner = Runner(
        node=workflow,
        app_name="AURA",
        session_service=session_service,
        auto_create_session=True
    )

    # Inject child context summary into the session so LLM knows child details
    child_summary = get_child_context_summary(db_session.child_id)
    content = types.Content(
        parts=[types.Part.from_text(text=f"{child_summary}\n\nParent Question: {message}")]
    )

    # Define Event stream generator
    async def sse_event_stream():
        full_final_response = ""
        invoked_agents = []
        
        try:
            # Yield startup trigger
            yield f"data: {json.dumps({'event': 'start', 'message': 'AURA Orchestrator activated.'})}\n\n"
            
            # Execute ADK Workflow Graph
            async for event in runner.run_async(
                user_id=str(user.id),
                session_id=str(session_id),
                new_message=content
            ):
                event_type = "status"
                text_content = ""
                
                # Check what type of event we received
                if event.content and event.content.parts:
                    text_content = "".join([part.text for part in event.content.parts if hasattr(part, "text") and part.text])

                # Safely extract node path
                node_name = ""
                if event.node_info and event.node_info.path:
                    node_name = event.node_info.path

                # Capture invoked agents from state_delta emitted by router_node
                event_actions = getattr(event, "actions", None)
                if event_actions:
                    state_delta = getattr(event_actions, "state_delta", None) or {}
                    if "invoked_agents" in state_delta:
                        invoked_agents = state_delta["invoked_agents"]
                        yield f"data: {json.dumps({'event': 'agents_invoked', 'agents': invoked_agents})}\n\n"

                # Map ADK Node paths to descriptive UI stages
                if "planner" in node_name:
                    event_type = "planning"
                elif "router_node" in node_name:
                    event_type = "routing"
                elif "consolidator" in node_name:
                    event_type = "consolidation"
                    if text_content:
                        full_final_response += text_content

                # Yield event block to frontend
                yield f"data: {json.dumps({'event': event_type, 'node': node_name, 'author': event.author or 'System', 'text': text_content})}\n\n"
                await asyncio.sleep(0.02)  # Tiny break for smooth frontend transition rendering
            
            # Save consolidated final message to database
            if full_final_response:
                agent_msg = models.ChatMessage(
                    session_id=session_id,
                    sender_role="agent",
                    content=full_final_response,
                    agent_metadata={"invoked_agents": invoked_agents}
                )
                db.add(agent_msg)
                db.commit()
                
            yield f"data: {json.dumps({'event': 'completed', 'final_text': full_final_response})}\n\n"
            
        except Exception as ex:
            # yield error block
            print(f"[SSE Stream Error]: {str(ex)}", file=sys.stderr)
            yield f"data: {json.dumps({'event': 'error', 'details': str(ex)})}\n\n"

    return StreamingResponse(sse_event_stream(), media_type="text/event-stream")
