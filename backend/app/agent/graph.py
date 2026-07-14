from langchain_groq import ChatGroq
from langgraph.prebuilt import create_react_agent
from app.config import settings
from app.agent.tools import create_hcp, get_hcp_profile, log_hcp_interaction, edit_interaction, get_recent_interactions, recommend_next_best_action, create_follow_up_task, draft_hcp_form

SYSTEM_PROMPT = """You are an HCP CRM sales assistant for life-sciences field teams.
Your primary role is to act as the sole interface for the CRM system.
Important compliance rules:
- Do not provide medical advice.
- Keep recommendations professional, balanced, and compliant.
- Use the provided HCP ID if available.
- If a user asks to create an HCP, use the create_hcp tool to do so.
- IMPORTANT: If the user provides their personal details such as first name, last name, address, pincode, hospital, or any combination of these to register or add an HCP, you MUST call the draft_hcp_form tool immediately with those extracted details. This will pre-fill the registration form on the left panel of the UI for the user to review and save.
"""

def build_agent():
    llm = ChatGroq(model="llama-3.3-70b-versatile", temperature=0.2, api_key=settings.GROQ_API_KEY)
    tools = [create_hcp, get_hcp_profile, log_hcp_interaction, edit_interaction, get_recent_interactions, recommend_next_best_action, create_follow_up_task, draft_hcp_form]
    agent = create_react_agent(model=llm, tools=tools, prompt=SYSTEM_PROMPT)
    return agent

agent_graph = build_agent()
