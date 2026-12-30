# 🏦 Horizon Bank — AI Customer Support & Escalation System

An end-to-end, Agentic AI banking customer support platform built with **FastAPI**, **LangChain**, **Google Gemini**, **ChromaDB (RAG)**, **SQLite**, and **Streamlit**. Designed around **Human-in-the-Loop (HITL) triage**: the AI agent automatically resolves routine policy questions and logs standard complaints, while escalating **critical fraud, OTP/PIN sharing, or high-value disputes (> ₹10,000)** straight to authenticated bank employees.

---

## ✨ Key Features

* **AI-First Triage & Auto-Resolution:** Handles high-volume routine inquiries (failed UPI/ATM timelines, KYC updates, credit card late fee waivers, account closure, OTP safety) directly from verified policy documents using RAG—marking routine tickets `RESOLVED` automatically.
* **Strict Banking Security Guardrails:** The AI agent and portals never ask for OTPs, ATM PINs, CVVs, passwords, or full card numbers.
* **Critical Escalation Protocol:** Fraud, unauthorized transactions, OTP/PIN sharing, or disputes above **₹10,000** are flagged as `CRITICAL` / `ESCALATED` and routed to human bank staff.
* **Role-Based Portal Separation:**
  * **Customer Portal (`customer_app.py`, port `8501`):** AI Support Chat + self-service **Track My Ticket** tab (no internal staff data exposed).
  * **Employee Staff Console (`employee_app.py`, port `8502`):** Password-protected console showing KPI metrics, filters (defaulting to `ESCALATED` critical cases), and ticket resolution controls (`OPEN` → `IN_PROGRESS` → `ESCALATED` → `RESOLVED`).
* **Full Ticket Lifecycle Tracking:** Tracks `ticket_id`, `customer_name`, `issue_summary`, `category`, `utr_number`, `amount`, `priority`, `status`, `resolution_note`, `created_at`, and `updated_at` in SQLite.

---

## 🏗️ Tech Stack

| Layer | Technology |
|---|---|
| **Backend API** | FastAPI + Uvicorn |
| **Agentic Framework** | LangChain (`create_agent`) |
| **LLM** | Google Gemini (`gemini-3.5-flash-lite`) |
| **RAG / Vector Store** | ChromaDB + HuggingFace Embeddings (`all-MiniLM-L6-v2`) |
| **Database** | SQLite (`complaints.db`) |
| **Frontend Portals** | Streamlit (separate Customer & Employee apps) |

---

## 📁 Project Structure

```text
ai_banking_support/
├── data/
│   └── banking_policies.txt     # Official Horizon Bank policy & security rulebook
├── backend/
│   ├── __init__.py
│   ├── database.py              # SQLite CRUD & ticket lifecycle management
│   ├── rag_setup.py             # ChromaDB vectorstore builder & policy search
│   ├── agent.py                 # LangChain + Gemini agent with 5 banking tools
│   └── main.py                  # FastAPI server & REST endpoints
├── frontend/
│   ├── customer_app.py          # Customer-facing chat & ticket tracker (Port 8501)
│   └── employee_app.py          # Password-protected staff console (Port 8502)
├── .env                         # API keys & staff credentials (not committed to Git)
├── .gitignore
├── requirements.txt
└── README.md


⚙️ Local Setup & Run Instructions
1. Clone the repository & create a virtual environment
git clone [https://github.com/](https://github.com/)<your-username>/ai_banking_support.git
cd ai_banking_support
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt



2. Configure environment variables

Create a .env file in the root folder:

GOOGLE_API_KEY=your_gemini_api_key_here
EMPLOYEE_PASSWORD=your_secure_staff_password
API_URL=[http://127.0.0.1:8000](http://127.0.0.1:8000)


3. Run all 3 services (3 separate terminals)

Terminal 1 — FastAPI Backend (http://127.0.0.1:8000):

python -m uvicorn backend.main:app --reload

(Interactive API docs available at http://127.0.0.1:8000/docs)

Terminal 2 — Customer Support Portal (http://localhost:8501):

streamlit run frontend/customer_app.py --server.port 8501

Terminal 3 — Employee Staff Console (http://localhost:8502):

streamlit run frontend/employee_app.py --server.port 8502