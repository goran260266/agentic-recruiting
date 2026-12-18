import os
import logging
import smtplib
from email.message import EmailMessage
from typing import TypedDict, Optional
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from langgraph.graph import StateGraph, START, END

from agentic_recruiting.prompts import (
    FilterResult,
    RagEvaluation,
    SYSTEM_PROMPT_FILTER,
    SYSTEM_PROMPT_RAG,
)

logger = logging.getLogger(__name__)

def get_models():
    """Initialisiert beide Modelle über OpenRouter."""
    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        raise ValueError("OPENROUTER_API_KEY ist nicht gesetzt.")

    llm_fast = ChatOpenAI(
        model=os.getenv("OPENROUTER_FAST_MODEL", "openai/gpt-4o-mini"),
        api_key=api_key,
        base_url="https://openrouter.ai/api/v1",
        temperature=0,
    )
    llm_smart = ChatOpenAI(
        model=os.getenv("OPENROUTER_MODEL", "openai/gpt-4o-mini"),
        api_key=api_key,
        base_url="https://openrouter.ai/api/v1",
        temperature=0,
    )
    return llm_fast, llm_smart

class AgentState(TypedDict):
    sender: str
    subject: str
    email_text: str
    pdf_text: str
    is_application: bool
    evaluation: Optional[RagEvaluation]

def check_if_application(state: AgentState):
    llm_fast, _ = get_models()
    structured_llm = llm_fast.with_structured_output(FilterResult)
    
    user_content = f"Betreff: {state['subject']}\n\nE-Mail-Text:\n{state['email_text'][:1500]}"
    result = structured_llm.invoke([
        SystemMessage(content=SYSTEM_PROMPT_FILTER),
        HumanMessage(content=user_content)
    ])
    logger.info(f"Filter-Ergebnis für '{state['subject']}': {result.is_application} ({result.reason})")
    return {"is_application": result.is_application}

def evaluate_rag_skills(state: AgentState):
    _, llm_smart = get_models()
    structured_llm = llm_smart.with_structured_output(RagEvaluation)
    
    user_content = (
        f"Absender: {state['sender']}\n"
        f"Betreff: {state['subject']}\n\n"
        f"--- ANSCHREIBEN ---\n{state['email_text']}\n\n"
        f"--- LEBENSLAUF (PDF) ---\n{state['pdf_text']}"
    )
    result = structured_llm.invoke([
        SystemMessage(content=SYSTEM_PROMPT_RAG),
        HumanMessage(content=user_content)
    ])
    return {"evaluation": result}

def send_hr_email(state: AgentState):
    eval_data = state["evaluation"]
    if not eval_data:
        return {}

    email_user = os.getenv("EMAIL_USER")
    email_pass = os.getenv("EMAIL_PASS")
    smtp_server = os.getenv("SMTP_SERVER")
    hr_recipient = os.getenv("HR_RECIPIENT")

    msg = EmailMessage()
    msg["Subject"] = (
        f"RAG-Bewerbung: {eval_data.candidate_name} "
        f"({eval_data.total_match_percent}% Match) -> {eval_data.recommendation}"
    )
    msg["From"] = email_user
    msg["To"] = hr_recipient

    body = f"""Neue Bewerbung geprüft für: {eval_data.candidate_name} ({state['sender']})
Ursprünglicher Betreff: {state['subject']}

==================================================
GESAMT-MATCH: {eval_data.total_match_percent}% | EMPFEHLUNG: {eval_data.recommendation.upper()}
==================================================
• RAG Bauen (Entwicklung): {eval_data.rag_build_score} / 10
• RAG Evaluieren (Testing): {eval_data.rag_eval_score} / 10

KI-Bewertung & Begründung:
{eval_data.summary}
"""
    msg.set_content(body)

    with smtplib.SMTP_SSL(smtp_server, 465) as smtp:
        smtp.login(email_user, email_pass)
        smtp.send_message(msg)

    logger.info(f"Bewertung für {eval_data.candidate_name} erfolgreich an {hr_recipient} gesendet.")
    return {}

def route_email(state: AgentState):
    return "evaluate" if state["is_application"] else END

def build_graph():
    workflow = StateGraph(AgentState)
    workflow.add_node("filter", check_if_application)
    workflow.add_node("evaluate", evaluate_rag_skills)
    workflow.add_node("notify", send_hr_email)

    workflow.add_edge(START, "filter")
    workflow.add_conditional_edges("filter", route_email, {"evaluate": "evaluate", END: END})
    workflow.add_edge("evaluate", "notify")
    workflow.add_edge("notify", END)

    return workflow.compile()
