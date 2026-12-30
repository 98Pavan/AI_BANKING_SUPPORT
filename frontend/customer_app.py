import os
import streamlit as st
import requests
from dotenv import load_dotenv

load_dotenv()

API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")

st.set_page_config(
    page_title="Horizon Bank — Customer Support",
    page_icon="🏦",
    layout="wide",
)

# Subtle professional styling
st.markdown("""
    <style>
    .security-banner {
        background-color: #f0f4f8;
        border-left: 4px solid #1b4f72;
        padding: 10px 14px;
        border-radius: 4px;
        font-size: 0.9rem;
        margin-bottom: 12px;
    }
    </style>
""", unsafe_allow_html=True)

st.title("🏦 Horizon Bank — Customer Support Portal")
st.markdown(
    '<div class="security-banner">'
    '🔒 <strong>Security Notice:</strong> Horizon Bank staff and AI assistants will never ask for your '
    'OTP, ATM PIN, CVV, or net banking password.'
    '</div>',
    unsafe_allow_html=True,
)

# Only customer-facing tabs (no employee dashboard here)
tab_chat, tab_track = st.tabs(["💬 AI Support Chat", "🔎 Track My Ticket"])


# =========================================================
# TAB 1: Customer AI Support Chat
# =========================================================
with tab_chat:
    if "messages" not in st.session_state:
        st.session_state.messages = [
            {
                "role": "assistant",
                "content": (
                    "Hello! Welcome to Horizon Bank Support. "
                    "I can help with banking policies (UPI, ATM, KYC, Credit Cards), "
                    "register complaints (please include UTR/amount if applicable), "
                    "escalate urgent fraud, or check an existing Ticket ID."
                ),
            }
        ]

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    user_input = st.bottom.chat_input("Type your banking question, complaint, or Ticket ID...")

    if user_input:
        st.session_state.messages.append({"role": "user", "content": user_input})
        with st.chat_message("user"):
            st.markdown(user_input)

        with st.chat_message("assistant"):
            with st.spinner("Processing your request..."):
                try:
                    response = requests.post(
                        f"{API_URL}/chat",
                        json={"message": user_input},
                        timeout=60,
                    )
                    if response.status_code == 200:
                        reply = response.json().get("reply", "No response received.")
                    else:
                        reply = f"⚠️ Service error ({response.status_code}): {response.text}"
                except requests.exceptions.ConnectionError:
                    reply = (
                        "⚠️ Cannot reach Horizon Bank backend service. "
                        "Make sure FastAPI is running (`python -m uvicorn backend.main:app --reload`)."
                    )
                except Exception as e:
                    reply = f"⚠️ Something went wrong: {e}"

                st.markdown(reply)

        st.session_state.messages.append({"role": "assistant", "content": reply})


# =========================================================
# TAB 2: Self-Service Ticket Tracker
# =========================================================
with tab_track:
    st.subheader("Check Your Complaint Status")
    st.caption("Enter the Ticket ID provided when your complaint was registered (e.g., TKT-1001).")

    col_in, col_btn = st.columns([3, 1])
    with col_in:
        ticket_id_input = st.text_input("Ticket ID", placeholder="TKT-1001", label_visibility="collapsed")
    with col_btn:
        search_clicked = st.button("Check Status", use_container_width=True, type="primary")

    if search_clicked:
        cleaned_id = ticket_id_input.strip().upper()
        if not cleaned_id:
            st.warning("Please enter a valid Ticket ID.")
        else:
            try:
                res = requests.get(f"{API_URL}/tickets/{cleaned_id}", timeout=15)
                if res.status_code == 200:
                    ticket = res.json().get("ticket", {})
                    status = ticket.get("status", "UNKNOWN")

                    # Color-coded status indicator
                    if status == "RESOLVED":
                        st.success(f"Status: **{status}**")
                    elif status == "ESCALATED":
                        st.error(f"Status: **{status}** (Critical Priority)")
                    elif status == "IN_PROGRESS":
                        st.warning(f"Status: **{status}**")
                    else:
                        st.info(f"Status: **{status}**")

                    c1, c2 = st.columns(2)
                    with c1:
                        st.write(f"**Ticket ID:** {ticket.get('ticket_id')}")
                        st.write(f"**Category:** {ticket.get('category')}")
                        st.write(f"**Priority:** {ticket.get('priority')}")
                    with c2:
                        st.write(f"**UTR / Ref:** {ticket.get('utr_number') or 'N/A'}")
                        st.write(f"**Amount:** ₹{ticket.get('amount')}" if ticket.get("amount") else "**Amount:** N/A")
                        st.write(f"**Last Updated:** {ticket.get('updated_at')}")

                    st.markdown("**Issue Summary:**")
                    st.write(ticket.get("issue_summary"))

                    st.markdown("**Employee Resolution Note:**")
                    note = ticket.get("resolution_note")
                    st.info(note if note else "Our support team is reviewing your complaint. No resolution note yet.")
                elif res.status_code == 404:
                    st.error(f"No ticket found with ID **{cleaned_id}**.")
                else:
                    st.error(f"Error ({res.status_code}): {res.text}")
            except requests.exceptions.ConnectionError:
                st.warning("Backend service is not running.")
            except Exception as e:
                st.error(f"Error checking ticket: {e}")
