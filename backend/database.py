import sqlite3                      # Built-in Python tool for SQLite database
from datetime import datetime       # Used to stamp created_at and updated_at times
from typing import List, Dict, Optional

# Name of our SQLite database file
DB_PATH = "complaints.db"


def get_connection():
    """Opens a connection to the SQLite database."""
    conn = sqlite3.connect(DB_PATH)   # Connects to complaints.db (creates it if missing)
    conn.row_factory = sqlite3.Row    # Lets us read columns by name (like row["ticket_id"])
    return conn


def init_db():
    """Creates the complaints table if it does not exist yet."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS complaints (
            id INTEGER PRIMARY KEY AUTOINCREMENT,   -- Auto-number: 1, 2, 3...
            ticket_id TEXT UNIQUE NOT NULL,         -- Friendly ID: TKT-1001, TKT-1002...
            customer_name TEXT,                     -- Name of the customer
            issue_summary TEXT NOT NULL,            -- Short description of the problem
            category TEXT NOT NULL,                 -- e.g., UPI, ATM, Fraud, KYC, Credit Card
            utr_number TEXT,                        -- Transaction reference / UTR / ATM ID (optional)
            amount REAL,                            -- Disputed amount in INR (optional)
            priority TEXT NOT NULL,                 -- e.g., MEDIUM, CRITICAL
            status TEXT NOT NULL,                   -- OPEN, IN_PROGRESS, ESCALATED, RESOLVED
            resolution_note TEXT,                   -- Written by the bank employee when solving it
            created_at TEXT NOT NULL,               -- When the ticket was created
            updated_at TEXT NOT NULL                -- When the ticket was last updated
        )
    """)

    conn.commit()                     # Save the table structure
    conn.close()                      # Close the file safely


def create_ticket(
    issue_summary: str,
    category: str = "General",
    priority: str = "MEDIUM",
    status: str = "OPEN",
    customer_name: str = "Customer",
    utr_number: Optional[str] = None,
    amount: Optional[float] = None,
) -> str:
    """Saves a new complaint ticket and returns its Ticket ID (e.g., TKT-1001)."""
    init_db()
    conn = get_connection()
    cursor = conn.cursor()

    # Count existing tickets to generate the next sequential Ticket ID
    cursor.execute("SELECT COUNT(*) FROM complaints")
    count = cursor.fetchone()[0]
    ticket_id = f"TKT-{1001 + count}"

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    cursor.execute("""
        INSERT INTO complaints (
            ticket_id, customer_name, issue_summary, category,
            utr_number, amount, priority, status, resolution_note,
            created_at, updated_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        ticket_id,
        customer_name,
        issue_summary,
        category,
        utr_number,
        amount,
        priority,
        status,
        "",          # Empty resolution note until a bank employee updates it
        now,
        now,
    ))

    conn.commit()
    conn.close()
    return ticket_id


def get_all_tickets() -> List[Dict]:
    """Returns all complaints (newest first) for the employee console."""
    init_db()
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM complaints ORDER BY id DESC")
    rows = cursor.fetchall()
    conn.close()

    return [dict(row) for row in rows]


def get_ticket_by_id(ticket_id: str) -> Optional[Dict]:
    """Finds one complaint ticket by its Ticket ID (used for live status tracking)."""
    init_db()
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT * FROM complaints WHERE ticket_id = ?",
        (ticket_id.strip().upper(),),
    )
    row = cursor.fetchone()
    conn.close()

    return dict(row) if row else None


def update_ticket(
    ticket_id: str,
    new_status: str,
    resolution_note: str = "",
) -> bool:
    """Updates a ticket's status and resolution note (used by bank employees)."""
    init_db()
    conn = get_connection()
    cursor = conn.cursor()

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    cursor.execute("""
        UPDATE complaints
        SET status = ?, resolution_note = ?, updated_at = ?
        WHERE ticket_id = ?
    """, (new_status.strip().upper(), resolution_note.strip(), now, ticket_id.strip().upper()))

    conn.commit()
    updated = cursor.rowcount > 0     # True if a matching ticket was found and updated
    conn.close()
    return updated
