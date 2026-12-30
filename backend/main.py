from fastapi import FastAPI, HTTPException                 # Creates the API server & handles errors cleanly
from fastapi.middleware.cors import CORSMiddleware         # Allows Streamlit portals to talk to FastAPI
from pydantic import BaseModel                             # Validates incoming JSON data

# Import our own functions from Part 2 and Part 4
from backend.agent import run_support_agent
from backend.database import (
    init_db,
    get_all_tickets,
    get_ticket_by_id,
    update_ticket,
)

# 1. Create the FastAPI application
app = FastAPI(
    title="Horizon Bank AI Support API",
    description="Backend API for Horizon Bank's Agentic AI Customer Support & Staff Console",
    version="2.0.0",
)

# 2. Enable CORS so our two Streamlit portals can communicate with this API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],       # Open for local development; restrict to your domain in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# 3. Make sure the SQLite database table exists when the server starts
@app.on_event("startup")
def on_startup():
    init_db()


# 4. Define the expected JSON shapes for incoming requests
class ChatRequest(BaseModel):
    message: str               # Customer's message


class TicketUpdateRequest(BaseModel):
    status: str                # OPEN, IN_PROGRESS, ESCALATED, or RESOLVED
    resolution_note: str = ""  # Optional note explaining how the employee resolved it


# 5. Health Check Endpoint
@app.get("/")
def root():
    return {"status": "running", "service": "Horizon Bank AI Support API"}


# 6. Customer Chat Endpoint (AI Agent with 4 tools)
@app.post("/chat")
def chat(request: ChatRequest):
    """Takes a customer message, runs our LangChain agent, and returns the reply."""
    if not request.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty.")

    try:
        reply = run_support_agent(request.message)
        return {"reply": reply}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# 7. List All Tickets Endpoint (For Employee Console)
@app.get("/tickets")
def list_tickets():
    """Returns all registered and escalated complaints (newest first)."""
    try:
        return {"tickets": get_all_tickets()}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# 8. Single Ticket Lookup Endpoint (For Customer Self-Service Tracking)
@app.get("/tickets/{ticket_id}")
def get_single_ticket(ticket_id: str):
    """Returns one ticket's live status and employee resolution note."""
    ticket = get_ticket_by_id(ticket_id)
    if not ticket:
        raise HTTPException(status_code=404, detail=f"Ticket {ticket_id} not found.")
    return {"ticket": ticket}


# 9. Update Ticket Endpoint (For Bank Employees to resolve or update tickets)
@app.patch("/tickets/{ticket_id}")
def modify_ticket(ticket_id: str, request: TicketUpdateRequest):
    """Updates a ticket's status and saves the employee's resolution note."""
    allowed_statuses = {"OPEN", "IN_PROGRESS", "ESCALATED", "RESOLVED"}
    new_status = request.status.strip().upper()

    if new_status not in allowed_statuses:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid status '{request.status}'. Allowed: {sorted(allowed_statuses)}",
        )

    updated = update_ticket(ticket_id, new_status, request.resolution_note)
    if not updated:
        raise HTTPException(status_code=404, detail=f"Ticket {ticket_id} not found.")

    return {
        "message": f"Ticket {ticket_id.upper()} updated to {new_status}.",
        "ticket": get_ticket_by_id(ticket_id),
    }
