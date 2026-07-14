import os

files = {
    "backend/requirements.txt": """fastapi
uvicorn[standard]
python-dotenv
pydantic
pydantic-settings
sqlalchemy
psycopg2-binary
langchain
langchain-groq
langgraph
""",
    "backend/.env": """GROQ_API_KEY=your_groq_api_key_here
# Example Postgres URL:
DATABASE_URL=postgresql://postgres:password@localhost:5432/hcp_crm
BACKEND_CORS_ORIGINS=http://localhost:5173
""",
    "backend/app/__init__.py": "",
    "backend/app/config.py": """from pydantic_settings import BaseSettings
from typing import List

class Settings(BaseSettings):
    GROQ_API_KEY: str
    DATABASE_URL: str = "postgresql://postgres:password@localhost:5432/hcp_crm"
    BACKEND_CORS_ORIGINS: str = "http://localhost:5173"

    @property
    def cors_origins(self) -> List[str]:
        return [origin.strip() for origin in self.BACKEND_CORS_ORIGINS.split(",")]

    class Config:
        env_file = ".env"

settings = Settings()
""",
    "backend/app/database.py": """from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from app.config import settings

connect_args = {}
if settings.DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

engine = create_engine(
    settings.DATABASE_URL,
    connect_args=connect_args,
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)

Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
""",
    "backend/app/models.py": """from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base

class HCP(Base):
    __tablename__ = "hcps"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    specialty = Column(String(255), nullable=True)
    organization = Column(String(255), nullable=True)
    territory = Column(String(255), nullable=True)
    email = Column(String(255), nullable=True)
    phone = Column(String(50), nullable=True)
    preferences = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    interactions = relationship("Interaction", back_populates="hcp", cascade="all, delete-orphan")
    tasks = relationship("FollowUpTask", back_populates="hcp", cascade="all, delete-orphan")

class Interaction(Base):
    __tablename__ = "interactions"

    id = Column(Integer, primary_key=True, index=True)
    hcp_id = Column(Integer, ForeignKey("hcps.id"), nullable=False)
    channel = Column(String(100), nullable=False)
    summary = Column(Text, nullable=False)
    sentiment = Column(String(50), nullable=True)
    objections = Column(Text, nullable=True)
    next_steps = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    hcp = relationship("HCP", back_populates="interactions")

class FollowUpTask(Base):
    __tablename__ = "follow_up_tasks"

    id = Column(Integer, primary_key=True, index=True)
    hcp_id = Column(Integer, ForeignKey("hcps.id"), nullable=False)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    due_date = Column(String(50), nullable=True)
    status = Column(String(50), default="open")
    created_at = Column(DateTime, default=datetime.utcnow)

    hcp = relationship("HCP", back_populates="tasks")
""",
    "backend/app/agent/__init__.py": "",
    "backend/app/agent/state.py": """from typing import TypedDict, Annotated, Optional
from langgraph.graph.message import add_messages

class AgentState(TypedDict):
    messages: Annotated[list, add_messages]
    hcp_id: Optional[int]
""",
    "backend/app/agent/tools.py": """from langchain_core.tools import tool
from app.database import SessionLocal
from app.models import HCP, Interaction, FollowUpTask

@tool
def get_hcp_profile(hcp_id: int) -> str:
    \"\"\"Get the CRM profile for a healthcare professional by HCP ID.\"\"\"
    db = SessionLocal()
    try:
        hcp = db.query(HCP).filter(HCP.id == hcp_id).first()
        if not hcp:
            return f"No HCP found with ID {hcp_id}."
        return f"HCP Profile: ID: {hcp.id}, Name: {hcp.name}, Specialty: {hcp.specialty}, Organization: {hcp.organization}, Territory: {hcp.territory}, Email: {hcp.email}, Phone: {hcp.phone}, Preferences: {hcp.preferences}, Created At: {hcp.created_at}"
    finally:
        db.close()

@tool
def log_hcp_interaction(hcp_id: int, channel: str, summary: str, sentiment: str = "neutral", objections: str = "", next_steps: str = "") -> str:
    \"\"\"Log a sales or medical-field interaction with an HCP.\"\"\"
    db = SessionLocal()
    try:
        hcp = db.query(HCP).filter(HCP.id == hcp_id).first()
        if not hcp:
            return f"No HCP found with ID {hcp_id}."
        interaction = Interaction(hcp_id=hcp_id, channel=channel, summary=summary, sentiment=sentiment, objections=objections, next_steps=next_steps)
        db.add(interaction)
        db.commit()
        db.refresh(interaction)
        return f"Interaction logged successfully with ID {interaction.id}."
    finally:
        db.close()

@tool
def edit_interaction(interaction_id: int, summary: str = None, sentiment: str = None, objections: str = None, next_steps: str = None) -> str:
    \"\"\"Allows modification of previously logged interaction data.\"\"\"
    db = SessionLocal()
    try:
        interaction = db.query(Interaction).filter(Interaction.id == interaction_id).first()
        if not interaction:
            return f"No Interaction found with ID {interaction_id}."
        if summary: interaction.summary = summary
        if sentiment: interaction.sentiment = sentiment
        if objections: interaction.objections = objections
        if next_steps: interaction.next_steps = next_steps
        db.commit()
        db.refresh(interaction)
        return f"Interaction {interaction_id} updated successfully."
    finally:
        db.close()

@tool
def get_recent_interactions(hcp_id: int, limit: int = 5) -> str:
    \"\"\"Retrieve recent interactions for a given HCP.\"\"\"
    db = SessionLocal()
    try:
        interactions = db.query(Interaction).filter(Interaction.hcp_id == hcp_id).order_by(Interaction.created_at.desc()).limit(limit).all()
        if not interactions: return f"No recent interactions found for HCP ID {hcp_id}."
        output = [f"Interaction ID: {i.id}, Date: {i.created_at}, Channel: {i.channel}, Summary: {i.summary}, Sentiment: {i.sentiment}, Objections: {i.objections}, Next Steps: {i.next_steps}" for i in interactions]
        return "\\n---\\n".join(output)
    finally:
        db.close()

@tool
def recommend_next_best_action(hcp_id: int) -> str:
    \"\"\"Recommend a compliant next best sales action based on HCP profile and recent interactions.\"\"\"
    db = SessionLocal()
    try:
        hcp = db.query(HCP).filter(HCP.id == hcp_id).first()
        if not hcp: return f"No HCP found with ID {hcp_id}."
        last_interaction = db.query(Interaction).filter(Interaction.hcp_id == hcp_id).order_by(Interaction.created_at.desc()).first()
        if not last_interaction: return f"Recommended next action for {hcp.name}: Schedule an introductory call to understand clinical priorities."
        if last_interaction.sentiment == "positive": return f"Recommended next action for {hcp.name}: Follow up with approved educational material."
        if last_interaction.sentiment == "negative": return f"Recommended next action for {hcp.name}: Acknowledge concerns from the previous interaction."
        return f"Recommended next action for {hcp.name}: Send a concise follow-up summarizing the last conversation."
    finally:
        db.close()

@tool
def create_follow_up_task(hcp_id: int, title: str, description: str = "", due_date: str = "") -> str:
    \"\"\"Create a follow-up task for an HCP.\"\"\"
    db = SessionLocal()
    try:
        hcp = db.query(HCP).filter(HCP.id == hcp_id).first()
        if not hcp: return f"No HCP found with ID {hcp_id}."
        task = FollowUpTask(hcp_id=hcp_id, title=title, description=description, due_date=due_date, status="open")
        db.add(task)
        db.commit()
        db.refresh(task)
        return f"Follow-up task created successfully with ID {task.id}."
    finally:
        db.close()
""",
    "backend/app/agent/graph.py": """from langchain_groq import ChatGroq
from langgraph.prebuilt import create_react_agent
from app.config import settings
from app.agent.tools import get_hcp_profile, log_hcp_interaction, edit_interaction, get_recent_interactions, recommend_next_best_action, create_follow_up_task

SYSTEM_PROMPT = \"\"\"You are an HCP CRM sales assistant for life-sciences field teams.
Important compliance rules:
- Do not provide medical advice.
- Keep recommendations professional, balanced, and compliant.
- Use the provided HCP ID if available.
\"\"\"

def build_agent():
    llm = ChatGroq(model="gemma2-9b-it", temperature=0.2, api_key=settings.GROQ_API_KEY)
    tools = [get_hcp_profile, log_hcp_interaction, edit_interaction, get_recent_interactions, recommend_next_best_action, create_follow_up_task]
    agent = create_react_agent(model=llm, tools=tools, prompt=SYSTEM_PROMPT)
    return agent

agent_graph = build_agent()
""",
    "backend/app/main.py": """from fastapi import FastAPI, Depends, HTTPException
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
    name: str
    specialty: Optional[str] = None
    organization: Optional[str] = None
    territory: Optional[str] = None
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
    hcp_context = f"\\nCurrent HCP ID: {payload.hcp_id}\\n" if payload.hcp_id else ""
    result = agent_graph.invoke({"messages": [{"role": "user", "content": f"{hcp_context}\\nUser request: {payload.message}"}]})
    return ChatResponse(answer=result["messages"][-1].content)
""",
    "frontend/package.json": """{
  "name": "hcp-crm-agent-frontend",
  "version": "1.0.0",
  "type": "module",
  "scripts": { "dev": "vite", "build": "vite build" },
  "dependencies": { "@reduxjs/toolkit": "^2.2.0", "axios": "^1.6.0", "react": "^18.2.0", "react-dom": "^18.2.0", "react-redux": "^9.1.0" },
  "devDependencies": { "@vitejs/plugin-react": "^4.2.0", "vite": "^5.0.0" }
}""",
    "frontend/vite.config.js": """import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
export default defineConfig({ plugins: [react()], server: { port: 5173 } });""",
    "frontend/src/main.jsx": """import React from "react";
import ReactDOM from "react-dom/client";
import { Provider } from "react-redux";
import App from "./App.jsx";
import { store } from "./store/store.js";
import "./assets/styles.css";

ReactDOM.createRoot(document.getElementById("root")).render(
  <React.StrictMode><Provider store={store}><App /></Provider></React.StrictMode>
);""",
    "frontend/src/store/store.js": """import { configureStore } from "@reduxjs/toolkit";
import crmReducer from "./crmSlice";
export const store = configureStore({ reducer: { crm: crmReducer } });""",
    "frontend/src/store/crmSlice.js": """import { createAsyncThunk, createSlice } from "@reduxjs/toolkit";
import axios from "axios";
const API_BASE = "http://localhost:8000";

export const fetchHcps = createAsyncThunk("crm/fetchHcps", async () => (await axios.get(`${API_BASE}/hcps`)).data);
export const createHcp = createAsyncThunk("crm/createHcp", async (payload) => (await axios.post(`${API_BASE}/hcps`, payload)).data);
export const createInteraction = createAsyncThunk("crm/createInteraction", async (payload) => (await axios.post(`${API_BASE}/interactions`, payload)).data);
export const sendChatMessage = createAsyncThunk("crm/sendChatMessage", async ({ message, hcp_id }) => {
  const res = await axios.post(`${API_BASE}/agent/chat`, { message, hcp_id });
  return { userMessage: message, assistantMessage: res.data.answer };
});

const crmSlice = createSlice({
  name: "crm", initialState: { hcps: [], selectedHcpId: null, messages: [], loading: false, error: null },
  reducers: {
    selectHcp: (state, action) => { state.selectedHcpId = action.payload; },
    addUserMessage: (state, action) => { state.messages.push({ role: "user", content: action.payload }); }
  },
  extraReducers: (builder) => {
    builder
      .addCase(fetchHcps.fulfilled, (state, action) => { state.hcps = action.payload; })
      .addCase(createHcp.fulfilled, (state, action) => { state.hcps.unshift(action.payload); state.selectedHcpId = action.payload.id; })
      .addCase(sendChatMessage.pending, (state) => { state.loading = true; })
      .addCase(sendChatMessage.fulfilled, (state, action) => { state.loading = false; state.messages.push({ role: "assistant", content: action.payload.assistantMessage }); })
      .addCase(sendChatMessage.rejected, (state, action) => { state.loading = false; state.error = action.error.message; });
  }
});
export const { selectHcp, addUserMessage } = crmSlice.actions;
export default crmSlice.reducer;""",
    "frontend/src/App.jsx": """import { useEffect } from "react";
import { useDispatch } from "react-redux";
import { fetchHcps } from "./store/crmSlice";
import Header from "./components/Header";
import HcpPanel from "./components/HcpPanel";
import InteractionForm from "./components/InteractionForm";
import ChatInterface from "./components/ChatInterface";

export default function App() {
  const dispatch = useDispatch();
  useEffect(() => { dispatch(fetchHcps()); }, [dispatch]);
  return (
    <div className="app">
      <Header />
      <main className="layout">
        <section className="sidebar"><HcpPanel /><InteractionForm /></section>
        <section className="main-panel"><ChatInterface /></section>
      </main>
    </div>
  );
}""",
    "frontend/src/components/Header.jsx": """export default function Header() { return <header className="header"><div><h1>HCP CRM Agent</h1><p>AI-assisted CRM workflow for field teams</p></div></header>; }""",
    "frontend/src/components/HcpPanel.jsx": """import { useState } from "react";
import { useDispatch, useSelector } from "react-redux";
import { createHcp, selectHcp } from "../store/crmSlice";

export default function HcpPanel() {
  const dispatch = useDispatch();
  const { hcps, selectedHcpId } = useSelector((state) => state.crm);
  const [form, setForm] = useState({ name: "", specialty: "", organization: "", territory: "", email: "", phone: "" });

  const handleChange = (e) => setForm({ ...form, [e.target.name]: e.target.value });
  const handleSubmit = (e) => {
    e.preventDefault();
    if (!form.name.trim()) return;
    dispatch(createHcp(form));
    setForm({ name: "", specialty: "", organization: "", territory: "", email: "", phone: "" });
  };

  return (
    <div className="card">
      <h2>HCPs</h2>
      <form onSubmit={handleSubmit} className="form">
        {["name", "specialty", "organization", "territory", "email", "phone"].map(field => (
            <input key={field} name={field} placeholder={field.charAt(0).toUpperCase() + field.slice(1)} value={form[field]} onChange={handleChange} />
        ))}
        <button type="submit">Add HCP</button>
      </form>
      <div className="hcp-list">
        {hcps.map((hcp) => (
          <button key={hcp.id} className={selectedHcpId === hcp.id ? "hcp-item active" : "hcp-item"} onClick={() => dispatch(selectHcp(hcp.id))}>
            <strong>{hcp.name}</strong><span>{hcp.specialty || "No specialty"}</span>
          </button>
        ))}
      </div>
    </div>
  );
}""",
    "frontend/src/components/InteractionForm.jsx": """import { useState } from "react";
import { useDispatch, useSelector } from "react-redux";
import { createInteraction } from "../store/crmSlice";

export default function InteractionForm() {
  const dispatch = useDispatch();
  const selectedHcpId = useSelector((state) => state.crm.selectedHcpId);
  const [form, setForm] = useState({ channel: "email", summary: "", sentiment: "neutral", objections: "", next_steps: "" });

  const handleChange = (e) => setForm({ ...form, [e.target.name]: e.target.value });
  const handleSubmit = (e) => {
    e.preventDefault();
    if (!selectedHcpId || !form.summary.trim()) return;
    dispatch(createInteraction({ hcp_id: selectedHcpId, ...form }));
    setForm({ channel: "email", summary: "", sentiment: "neutral", objections: "", next_steps: "" });
  };

  return (
    <div className="card">
      <h2>Log Interaction</h2>
      {!selectedHcpId && <p className="muted">Select an HCP first.</p>}
      <form onSubmit={handleSubmit} className="form">
        <select name="channel" value={form.channel} onChange={handleChange} disabled={!selectedHcpId}>
          <option value="email">Email</option><option value="call">Call</option><option value="meeting">Meeting</option><option value="conference">Conference</option>
        </select>
        <textarea name="summary" placeholder="Interaction summary" value={form.summary} onChange={handleChange} disabled={!selectedHcpId} />
        <select name="sentiment" value={form.sentiment} onChange={handleChange} disabled={!selectedHcpId}>
          <option value="positive">Positive</option><option value="neutral">Neutral</option><option value="negative">Negative</option>
        </select>
        <textarea name="objections" placeholder="Objections or concerns" value={form.objections} onChange={handleChange} disabled={!selectedHcpId} />
        <textarea name="next_steps" placeholder="Next steps" value={form.next_steps} onChange={handleChange} disabled={!selectedHcpId} />
        <button type="submit" disabled={!selectedHcpId}>Save Interaction</button>
      </form>
    </div>
  );
}""",
    "frontend/src/components/ChatInterface.jsx": """import { useState } from "react";
import { useDispatch, useSelector } from "react-redux";
import { addUserMessage, sendChatMessage } from "../store/crmSlice";

export default function ChatInterface() {
  const dispatch = useDispatch();
  const { messages, loading, selectedHcpId } = useSelector((state) => state.crm);
  const [message, setMessage] = useState("");

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!message.trim()) return;
    dispatch(addUserMessage(message));
    dispatch(sendChatMessage({ message, hcp_id: selectedHcpId }));
    setMessage("");
  };

  return (
    <div className="chat card">
      <div className="chat-header"><h2>CRM Agent</h2><p>{selectedHcpId ? `Current HCP ID: ${selectedHcpId}` : "No HCP selected"}</p></div>
      <div className="messages">
        {messages.map((msg, index) => (
          <div key={index} className={`message ${msg.role}`}><strong>{msg.role === "user" ? "You" : "Agent"}</strong><p>{msg.content}</p></div>
        ))}
        {loading && <div className="message assistant">Thinking...</div>}
      </div>
      <form onSubmit={handleSubmit} className="chat-input">
        <input placeholder="Ask the CRM agent..." value={message} onChange={(e) => setMessage(e.target.value)} />
        <button type="submit">Send</button>
      </form>
    </div>
  );
}""",
    "frontend/src/assets/styles.css": """@import url("https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap");
* { box-sizing: border-box; }
body { margin: 0; font-family: Inter, system-ui, sans-serif; background: #f4f7fb; color: #182230; }
.header { background: #102a43; color: white; padding: 24px 40px; }
.layout { display: grid; grid-template-columns: 380px 1fr; gap: 24px; padding: 24px; }
.sidebar { display: flex; flex-direction: column; gap: 24px; }
.card { background: white; border-radius: 16px; padding: 20px; box-shadow: 0 8px 24px rgba(15,23,42,0.08); }
.form { display: flex; flex-direction: column; gap: 10px; }
input, textarea, select { width: 100%; border: 1px solid #d0d7de; border-radius: 10px; padding: 10px 12px; font: inherit; }
button { border: none; border-radius: 10px; padding: 10px 14px; background: #2563eb; color: white; font-weight: 600; cursor: pointer; }
button:disabled { background: #94a3b8; cursor: not-allowed; }
.hcp-list { margin-top: 16px; display: flex; flex-direction: column; gap: 8px; }
.hcp-item { text-align: left; background: #f8fafc; color: #182230; border: 1px solid #e2e8f0; }
.hcp-item.active { background: #dbeafe; border-color: #2563eb; }
.chat { height: calc(100vh - 150px); display: flex; flex-direction: column; }
.chat-header { border-bottom: 1px solid #e2e8f0; margin-bottom: 12px; }
.messages { flex: 1; overflow-y: auto; padding: 8px; }
.message { margin-bottom: 14px; padding: 12px 14px; border-radius: 12px; max-width: 80%; }
.message.user { margin-left: auto; background: #2563eb; color: white; }
.message.assistant { background: #f1f5f9; color: #182230; }
.chat-input { display: flex; gap: 10px; border-top: 1px solid #e2e8f0; padding-top: 14px; }
.chat-input input { flex: 1; }
""",
    "README.md": """# HCP CRM Agent

A full-stack CRM assistant for healthcare professional field engagement workflows.

## AI Agent Role (LangGraph)
The LangGraph agent acts as an intelligent orchestrator for the CRM. It processes natural language inputs from field representatives, understands the context of the HCP they are dealing with, and seamlessly executes backend actions via its toolset. It allows representatives to bypass rigid forms and use conversational AI to extract entities, summarize meetings, and structure CRM data efficiently.

## LangGraph Tools
1. **Log Interaction**: Captures interaction data by taking unstructured input from the rep, summarizing it, extracting sentiment and objections, and saving it to the database.
2. **Edit Interaction**: Allows modification of previously logged interaction data, ensuring CRM accuracy if a rep makes a mistake or needs to append notes.
3. **Get HCP Profile**: Fetches CRM profile data for contextual awareness.
4. **Get Recent Interactions**: Retrieves historical context for a specific HCP.
5. **Recommend Next Best Action**: Recommends compliant, context-aware sales actions based on historical sentiment.
6. **Create Follow Up Task**: Creates actionable tasks in the CRM.

## Setup
(See instructions in source prompt)
"""
}

for path, content in files.items():
    full_path = os.path.join(os.getcwd(), path)
    os.makedirs(os.path.dirname(full_path), exist_ok=True)
    with open(full_path, "w", encoding="utf-8") as f:
        f.write(content)

print("Project files generated successfully!")
