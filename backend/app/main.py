from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, Any, List
from app.config import settings
from app.database import Base, engine, get_db
from app.models import HCP, Interaction, FollowUpTask
from app.agent.graph import agent_graph

Base.metadata.create_all(bind=engine)
app = FastAPI(title="HCP CRM Agent API", version="1.0.0")

app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins, allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

class HCPCreate(BaseModel):
    first_name: str
    last_name: str
    specialty: Optional[str] = None
    hospital: Optional[str] = None
    address: Optional[str] = None
    pincode: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    preferences: Optional[dict[str, Any]] = None

class HCPResponse(HCPCreate):
    id: int
    class Config: from_attributes = True

class InteractionCreate(BaseModel):
    hcp_id: int
    channel: str
    summary: str
    sentiment: Optional[str] = "neutral"
    objections: Optional[str] = None
    next_steps: Optional[str] = None

class InteractionResponse(InteractionCreate):
    id: int
    class Config: from_attributes = True

class ChatRequest(BaseModel):
    message: str
    hcp_id: Optional[int] = None

class ChatResponse(BaseModel):
    answer: str
    extracted_hcp_data: Optional[dict[str, Any]] = None

@app.get("/")
def root(): return {"message": "HCP CRM Agent API is running", "docs": "/docs"}

@app.post("/hcps", response_model=HCPResponse)
def create_hcp(payload: HCPCreate, db: Session = Depends(get_db)):
    hcp = HCP(**payload.model_dump())
    db.add(hcp)
    db.commit()
    db.refresh(hcp)
    return hcp

@app.get("/hcps", response_model=List[HCPResponse])
def list_hcps(db: Session = Depends(get_db)):
    return db.query(HCP).order_by(HCP.created_at.desc()).all()

@app.post("/interactions", response_model=InteractionResponse)
def create_interaction(payload: InteractionCreate, db: Session = Depends(get_db)):
    hcp = db.query(HCP).filter(HCP.id == payload.hcp_id).first()
    if not hcp: raise HTTPException(status_code=404, detail="HCP not found")
    interaction = Interaction(**payload.model_dump())
    db.add(interaction)
    db.commit()
    db.refresh(interaction)
    return interaction

@app.post("/agent/chat", response_model=ChatResponse)
def chat(payload: ChatRequest):
    hcp_context = f"\nCurrent HCP ID: {payload.hcp_id}\n" if payload.hcp_id else ""
    result = agent_graph.invoke({"messages": [{"role": "user", "content": f"{hcp_context}\nUser request: {payload.message}"}]})
    
    # Check if the agent called the draft_hcp_form tool
    extracted_hcp_data = None
    for msg in reversed(result["messages"]):
        if hasattr(msg, "tool_calls"):
            for call in msg.tool_calls:
                if call["name"] == "draft_hcp_form":
                    extracted_hcp_data = call["args"]
                    break
        if extracted_hcp_data:
            break

    return ChatResponse(answer=result["messages"][-1].content, extracted_hcp_data=extracted_hcp_data)
