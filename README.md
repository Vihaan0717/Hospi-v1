# HCP CRM Agent — AI-First Log Interaction Screen

A full-stack AI-powered CRM module for life-science field representatives, featuring a **conversational AI agent** (LangGraph + Groq) and a **structured form** for logging HCP (Healthcare Professional) interactions.

---

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | React + Vite, Redux Toolkit, Axios |
| Backend | Python, FastAPI, SQLAlchemy |
| AI Agent | LangGraph (`create_react_agent`) |
| LLM | Groq — `llama-3.3-70b-versatile` |
| Database | SQLite (dev) / PostgreSQL (production) |
| Font | Google Inter |

---

## Features

- **Dual-mode Interaction Logging**: Use the structured form OR natural language chat
- **AI Auto-fill**: Type HCP details in chat → form auto-populates
- **LLM Entity Extraction**: Raw meeting notes are processed by Groq LLM to extract sentiment, objections, and next steps
- **6 LangGraph Tools**: All accessible from the chat interface

---

## LangGraph Agent & Tools

The LangGraph `create_react_agent` acts as a CRM orchestrator — it interprets natural language from field reps and calls the right backend tools automatically.

### Tools

| # | Tool | Description |
|---|---|---|
| 1 | `log_hcp_interaction` | Accepts raw meeting notes and uses the **Groq LLM** to extract a structured summary, sentiment, objections, and next steps before saving to the DB |
| 2 | `edit_interaction` | Modifies previously logged interaction data by interaction ID |
| 3 | `get_hcp_profile` | Fetches full CRM profile for an HCP by ID for contextual awareness |
| 4 | `get_recent_interactions` | Retrieves last N interactions for an HCP |
| 5 | `recommend_next_best_action` | Recommends a compliant next sales action based on sentiment history |
| 6 | `create_follow_up_task` | Creates a CRM follow-up task with title, description, and due date |
| 7 | `draft_hcp_form` | Extracts HCP details from chat and pre-fills the Add HCP Profile form in the UI |
| 8 | `create_hcp` | Saves a new HCP profile to the database |

---

## Project Structure

```
Newpro/
├── backend/
│   ├── app/
│   │   ├── agent/
│   │   │   ├── graph.py       # LangGraph agent setup
│   │   │   └── tools.py       # All 8 LangGraph tools
│   │   ├── config.py          # Settings (Groq API key, DB URL)
│   │   ├── database.py        # SQLAlchemy engine & session
│   │   ├── models.py          # HCP, Interaction, FollowUpTask models
│   │   └── main.py            # FastAPI app & endpoints
│   ├── requirements.txt
│   └── .env                   # Environment variables (not committed)
└── frontend/
    ├── src/
    │   ├── components/
    │   │   ├── ChatInterface.jsx       # AI chat sidebar
    │   │   ├── LogInteractionScreen.jsx # Form + Add HCP tabs
    │   │   └── Header.jsx
    │   ├── store/
    │   │   ├── crmSlice.js    # Redux state (HCPs, draftHcp, messages)
    │   │   └── store.js
    │   ├── assets/styles.css
    │   └── App.jsx
    └── index.html
```

---

## Setup & Run

### Prerequisites
- Python 3.10+
- Node.js 18+
- A [Groq API key](https://console.groq.com/)

### Backend

```bash
cd backend

# Create and activate virtual environment
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # macOS/Linux

# Install dependencies
pip install -r requirements.txt

# Create .env file
cp .env.example .env
# Edit .env and set your GROQ_API_KEY

# Run the server
uvicorn app.main:app --reload
```

The API will be available at `http://localhost:8000`. Docs at `http://localhost:8000/docs`.

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` in your browser.

---

## Environment Variables (`.env`)

```env
GROQ_API_KEY=your_groq_api_key_here

# SQLite (development default)
DATABASE_URL=sqlite:///./hcp_crm.db

# PostgreSQL (production)
# DATABASE_URL=postgresql://user:password@localhost:5432/hcp_crm

BACKEND_CORS_ORIGINS=http://localhost:5173
```

---

## Demo — How to Test All 6 Tools

Use the **quick-prompt chip buttons** in the AI chat sidebar:

1. **📋 Log Interaction** — Logs raw notes using LLM extraction
2. **✏️ Edit Interaction** — Edits a logged interaction by ID
3. **👤 Get HCP Profile** — Fetches an HCP profile
4. **📜 Recent Interactions** — Lists recent interactions for an HCP
5. **🎯 Next Best Action** — Recommends next sales step
6. **✅ Create Follow-up** — Creates a CRM task

Or type naturally:
> *"Log interaction for HCP ID 1 via Meeting: Had a great discussion about OncoBoost, doctor was very positive, no objections raised."*

The LLM will extract structured fields and save them automatically.
