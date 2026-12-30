import os                                                       # Helps read environment variables (API keys)
from typing import Optional                                     # Marks optional tool fields like utr_number & amount
from dotenv import load_dotenv                                  # Loads keys from your .env file
from langchain_core.tools import tool                           # Turns a normal Python function into an AI tool
from langchain.agents import create_agent                       # LangChain 1.x agent builder
from langchain_google_genai import ChatGoogleGenerativeAI       # Connects to Google Gemini

# Import our own functions from Part 2 and Part 3
from backend.rag_setup import search_policies
from backend.database import create_ticket, get_ticket_by_id

# Load secret API keys from the .env file into memory
load_dotenv()


# ---------------------------------------------------------
# 1. Define the 4 Banking Tools the AI Agent Can Use
# ---------------------------------------------------------
@tool
def search_banking_policies(query: str) -> str:
    """Search Horizon Bank's official policies for rules on failed UPI/ATM transactions,
    fraud liability, security/OTP rules, credit card late fees, KYC updates, or account closure."""
    return search_policies(query)                               # Calls ChromaDB RAG search (Part 3)


@tool
def register_complaint(
    issue_summary: str,
    category: str = "General",
    customer_name: str = "Customer",
    utr_number: Optional[str] = None,
    amount: Optional[float] = None,
) -> str:
    """Register a standard, non-critical customer banking complaint (such as delayed UPI reversal,
    failed ATM withdrawal, late fee waiver, or KYC delay) into the database and return a Ticket ID."""
    ticket_id = create_ticket(                                  # Saves ticket to SQLite (Part 2)
        issue_summary=issue_summary,
        category=category,
        priority="MEDIUM",
        status="OPEN",
        customer_name=customer_name,
        utr_number=utr_number,
        amount=amount,
    )
    return (
        f"Complaint registered successfully. Ticket ID: {ticket_id} "
        f"(Status: OPEN, Priority: MEDIUM)."
    )


@tool
def escalate_to_employee(
    issue_summary: str,
    category: str = "Fraud / Escalation",
    customer_name: str = "Customer",
    utr_number: Optional[str] = None,
    amount: Optional[float] = None,
) -> str:
    """Escalate urgent, fraud, unauthorized transactions, OTP/PIN sharing incidents,
    account takeover, or disputed transactions above ₹10,000 directly to a human bank employee."""
    ticket_id = create_ticket(                                  # Saves as CRITICAL/ESCALATED in SQLite
        issue_summary=issue_summary,
        category=category,
        priority="CRITICAL",
        status="ESCALATED",
        customer_name=customer_name,
        utr_number=utr_number,
        amount=amount,
    )
    return (
        f"This case has been immediately escalated to a human banking employee. "
        f"Ticket ID: {ticket_id} (Status: ESCALATED, Priority: CRITICAL)."
    )


@tool
def check_ticket_status(ticket_id: str) -> str:
    """Check the live status and employee resolution note of an existing complaint using its Ticket ID (e.g., TKT-1001)."""
    ticket = get_ticket_by_id(ticket_id)
    if not ticket:
        return f"No complaint found with Ticket ID '{ticket_id}'. Please double-check the ID."

    note = ticket.get("resolution_note") or "No employee resolution note yet."
    return (
        f"Ticket ID: {ticket['ticket_id']}\n"
        f"Category: {ticket['category']}\n"
        f"Priority: {ticket['priority']}\n"
        f"Status: {ticket['status']}\n"
        f"Resolution Note: {note}\n"
        f"Last Updated: {ticket['updated_at']}"
    )


# Put all 4 tools into one list for the agent
tools = [
    search_banking_policies,
    register_complaint,
    escalate_to_employee,
    check_ticket_status,
]


# ---------------------------------------------------------
# 2. Connect to Google Gemini
# ---------------------------------------------------------
def get_llm():
    """Connects directly to Google Gemini using GOOGLE_API_KEY from .env."""
    if not os.getenv("GEMINI_API_KEY"):
        raise ValueError("Please set Gemini_API_KEY in your .env file.")

    return ChatGoogleGenerativeAI(model="gemini-3.5-flash-lite", temperature=0)


# ---------------------------------------------------------
# 3. System Prompt & Agent Runner
# ---------------------------------------------------------
SYSTEM_PROMPT = """You are Horizon Bank's AI Customer Support Specialist.
Always follow these rules:
- Security: Never ask for OTP, ATM PIN, CVV, passwords, or full card numbers.
- Accuracy: For any banking rule or timeline, call `search_banking_policies` first and base your answer strictly on the policy document.
- Triage:
  * Routine policy/info questions -> call `resolve_issue_automatically` and mark the ticket RESOLVED.
  * Standard complaints needing verification (e.g., failed UPI/ATM past reversal window, fee waiver) -> call `register_complaint` (status OPEN).
  * Fraud, unauthorized transactions, OTP/PIN sharing, or amounts > ₹10,000 -> call `escalate_to_employee` immediately (status ESCALATED, priority CRITICAL).
  * Existing ticket status queries -> call `check_ticket_status`.

Always format your reply clearly using this exact structure (skip any line that doesn't apply):

**Summary:** One clear sentence acknowledging the customer's issue.
**Policy / Resolution:** The exact rule, timeline, or action taken from Horizon Bank policy.
**Ticket Details:** Ticket ID (`TKT-XXXX`) and Status (`OPEN` / `RESOLVED` / `ESCALATED`).
**Next Steps:** Clear bullet points telling the customer exactly what to do next (e.g., share UTR/reference number, wait T+1 business days, or track using their Ticket ID).

Write in a polite, concise, easy-to-read tone. Never output raw JSON, dictionaries, or tool metadata."""


def run_support_agent(user_message: str) -> str:
    """Takes one customer message, runs the agent, and returns clean formatted text."""
    agent = create_agent(
        model=get_llm(),
        tools=tools,
        system_prompt=SYSTEM_PROMPT,
    )
    result = agent.invoke({"messages": [{"role": "user", "content": user_message}]})
    content = result["messages"][-1].content

    # Extract only the plain text when Gemini returns a list of content blocks
    if isinstance(content, list):
        return "\n".join(
            block["text"] for block in content if isinstance(block, dict) and "text" in block
        ).strip()

    return str(content).strip()
