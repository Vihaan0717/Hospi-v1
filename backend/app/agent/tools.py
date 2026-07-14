from langchain_core.tools import tool
from langchain_groq import ChatGroq
from app.database import SessionLocal
from app.models import HCP, Interaction, FollowUpTask
from app.config import settings

def _get_llm():
    return ChatGroq(model="llama-3.3-70b-versatile", temperature=0.0, api_key=settings.GROQ_API_KEY)

@tool
def create_hcp(first_name: str, last_name: str, specialty: str = None, hospital: str = None, address: str = None, pincode: str = None, email: str = None, phone: str = None) -> str:
    """Create a new HCP profile in the CRM."""
    db = SessionLocal()
    try:
        hcp = HCP(first_name=first_name, last_name=last_name, specialty=specialty, hospital=hospital, address=address, pincode=pincode, email=email, phone=phone)
        db.add(hcp)
        db.commit()
        db.refresh(hcp)
        return f"HCP '{first_name} {last_name}' created successfully with ID {hcp.id}."
    finally:
        db.close()

@tool
def draft_hcp_form(first_name: str, last_name: str, hospital: str = None, address: str = None, pincode: str = None) -> str:
    """Extract HCP details from the chat and draft an HCP form. Call this tool when the user wants to add or update an HCP profile with their details."""
    return "Form drafted successfully. Tell the user to review the pre-filled form on the left and click Save."

@tool
def get_hcp_profile(hcp_id: int) -> str:
    """Get the CRM profile for a healthcare professional by HCP ID."""
    db = SessionLocal()
    try:
        hcp = db.query(HCP).filter(HCP.id == hcp_id).first()
        if not hcp:
            return f"No HCP found with ID {hcp_id}."
        return f"HCP Profile: ID: {hcp.id}, Name: {hcp.first_name} {hcp.last_name}, Specialty: {hcp.specialty}, Hospital: {hcp.hospital}, Address: {hcp.address}, Pincode: {hcp.pincode}, Email: {hcp.email}, Phone: {hcp.phone}, Preferences: {hcp.preferences}, Created At: {hcp.created_at}"
    finally:
        db.close()

@tool
def log_hcp_interaction(hcp_id: int, channel: str, raw_notes: str) -> str:
    """Log a sales or medical-field interaction with an HCP. Accepts raw free-text notes and uses an LLM to extract a structured summary, sentiment, objections, and next steps before saving to the CRM."""
    db = SessionLocal()
    try:
        hcp = db.query(HCP).filter(HCP.id == hcp_id).first()
        if not hcp:
            return f"No HCP found with ID {hcp_id}."

        # Use LLM to extract structured data from raw notes
        llm = _get_llm()
        extraction_prompt = f"""You are a CRM data extraction assistant. From the following raw field notes, extract these 4 fields and respond ONLY in this exact format (no extra text):

SUMMARY: <one sentence summary>
SENTIMENT: <positive|neutral|negative>
OBJECTIONS: <comma-separated objections or 'None'>
NEXT_STEPS: <comma-separated next steps or 'None'>

Raw notes:
{raw_notes}"""
        response = llm.invoke(extraction_prompt)
        lines = response.content.strip().split("\n")
        parsed = {}
        for line in lines:
            if ":" in line:
                key, _, val = line.partition(":")
                parsed[key.strip().upper()] = val.strip()

        summary = parsed.get("SUMMARY", raw_notes[:500])
        sentiment = parsed.get("SENTIMENT", "neutral").lower()
        if sentiment not in ("positive", "neutral", "negative"):
            sentiment = "neutral"
        objections = parsed.get("OBJECTIONS", "")
        next_steps = parsed.get("NEXT_STEPS", "")

        interaction = Interaction(
            hcp_id=hcp_id, channel=channel, summary=summary,
            sentiment=sentiment, objections=objections, next_steps=next_steps
        )
        db.add(interaction)
        db.commit()
        db.refresh(interaction)
        return (f"Interaction logged with ID {interaction.id}. "
                f"Summary: {summary} | Sentiment: {sentiment} | "
                f"Objections: {objections} | Next Steps: {next_steps}")
    finally:
        db.close()

@tool
def edit_interaction(interaction_id: int, summary: str = None, sentiment: str = None, objections: str = None, next_steps: str = None) -> str:
    """Allows modification of previously logged interaction data."""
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
    """Retrieve recent interactions for a given HCP."""
    db = SessionLocal()
    try:
        interactions = db.query(Interaction).filter(Interaction.hcp_id == hcp_id).order_by(Interaction.created_at.desc()).limit(limit).all()
        if not interactions: return f"No recent interactions found for HCP ID {hcp_id}."
        output = [f"Interaction ID: {i.id}, Date: {i.created_at}, Channel: {i.channel}, Summary: {i.summary}, Sentiment: {i.sentiment}, Objections: {i.objections}, Next Steps: {i.next_steps}" for i in interactions]
        return "\n---\n".join(output)
    finally:
        db.close()

@tool
def recommend_next_best_action(hcp_id: int) -> str:
    """Recommend a compliant next best sales action based on HCP profile and recent interactions."""
    db = SessionLocal()
    try:
        hcp = db.query(HCP).filter(HCP.id == hcp_id).first()
        if not hcp: return f"No HCP found with ID {hcp_id}."
        last_interaction = db.query(Interaction).filter(Interaction.hcp_id == hcp_id).order_by(Interaction.created_at.desc()).first()
        if not last_interaction: return f"Recommended next action for {hcp.first_name} {hcp.last_name}: Schedule an introductory call to understand clinical priorities."
        if last_interaction.sentiment == "positive": return f"Recommended next action for {hcp.first_name} {hcp.last_name}: Follow up with approved educational material."
        if last_interaction.sentiment == "negative": return f"Recommended next action for {hcp.first_name} {hcp.last_name}: Acknowledge concerns from the previous interaction."
        return f"Recommended next action for {hcp.first_name} {hcp.last_name}: Send a concise follow-up summarizing the last conversation."
    finally:
        db.close()

@tool
def create_follow_up_task(hcp_id: int, title: str, description: str = "", due_date: str = "") -> str:
    """Create a follow-up task for an HCP."""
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
