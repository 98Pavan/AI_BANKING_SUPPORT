import os
import streamlit as st
import requests
import pandas as pd
from dotenv import load_dotenv

load_dotenv()

API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")
EMPLOYEE_PASSWORD = os.getenv("EMPLOYEE_PASSWORD", "horizon123")

st.set_page_config(
    page_title="Horizon Bank — Staff Console",
    page_icon="🧑‍💼",
    layout="wide",
)

# Track employee authentication state
if "is_authenticated" not in st.session_state:
    st.session_state.is_authenticated = False


# =========================================================
# LOGIN SCREEN (Shown until authenticated)
# =========================================================
if not st.session_state.is_authenticated:
    st.title("🔒 Horizon Bank — Internal Staff Console")
    st.caption("Authorized bank employees only. All actions are logged.")

    col_login, _ = st.columns([1, 2])
    with col_login:
        pwd = st.text_input("Employee Password", type="password")
        if st.button("Sign In", type="primary", use_container_width=True):
            if pwd == EMPLOYEE_PASSWORD:
                st.session_state.is_authenticated = True
                st.rerun()
            else:
                st.error("Invalid password. Access denied.")
    st.stop()


# =========================================================
# AUTHENTICATED EMPLOYEE CONSOLE
# =========================================================
col_title, col_refresh, col_logout = st.columns([4, 1, 1])
with col_title:
    st.title("🧑‍💼 Horizon Bank — Staff Resolution Console")
with col_refresh:
    st.write("")
    st.button("🔄 Refresh", use_container_width=True)
with col_logout:
    st.write("")
    if st.button("Sign Out", use_container_width=True):
        st.session_state.is_authenticated = False
        st.rerun()

try:
    res = requests.get(f"{API_URL}/tickets", timeout=15)
    if res.status_code != 200:
        st.error(f"Failed to load tickets ({res.status_code}): {res.text}")
        st.stop()

    tickets = res.json().get("tickets", [])
    if not tickets:
        st.info("No complaint tickets found in the database yet.")
        st.stop()

    df = pd.DataFrame(tickets)

    # Top KPI Metrics
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Total Tickets", len(df))
    m2.metric("Escalated (Critical)", int((df["status"] == "ESCALATED").sum()))
    m3.metric("Open / In Progress", int(df["status"].isin(["OPEN", "IN_PROGRESS"]).sum()))
    m4.metric("Resolved", int((df["status"] == "RESOLVED").sum()))

    st.divider()

    # Filter bar
    f1, f2 = st.columns(2)
    with f1:
        status_filter = st.selectbox(
            "Filter by Status (Critical escalations needing human approval shown first)",
            ["ESCALATED", "OPEN", "IN_PROGRESS", "RESOLVED", "ALL"],
        )

    with f2:
        categories = ["ALL"] + sorted(df["category"].dropna().unique().tolist())
        cat_filter = st.selectbox("Filter by Category", categories)

    filtered_df = df.copy()
    if status_filter != "ALL":
        filtered_df = filtered_df[filtered_df["status"] == status_filter]
    if cat_filter != "ALL":
        filtered_df = filtered_df[filtered_df["category"] == cat_filter]

    # Display tickets table
    display_cols = [
        "ticket_id", "customer_name", "category", "utr_number",
        "amount", "priority", "status", "issue_summary", "resolution_note", "updated_at"
    ]
    cols_to_show = [c for c in display_cols if c in filtered_df.columns]
    st.dataframe(filtered_df[cols_to_show], use_container_width=True, hide_index=True)

    st.divider()

    # Ticket Resolution Action Panel
    st.subheader("Update Ticket Status & Resolution Note")
    ticket_ids = df["ticket_id"].tolist()

    u1, u2 = st.columns([1, 1])
    with u1:
        selected_ticket = st.selectbox("Select Ticket ID", ticket_ids)
    with u2:
        new_status = st.selectbox("New Status", ["IN_PROGRESS", "RESOLVED", "ESCALATED", "OPEN"])

    current_row = df[df["ticket_id"] == selected_ticket].iloc[0]
    resolution_note = st.text_area(
        "Resolution Note (visible to the customer when tracking their Ticket ID)",
        value=str(current_row.get("resolution_note") or ""),
        placeholder="e.g., Verified with NPCI gateway. Reversal credited to customer account.",
    )

    if st.button("Save Update", type="primary"):
        upd = requests.patch(
            f"{API_URL}/tickets/{selected_ticket}",
            json={"status": new_status, "resolution_note": resolution_note},
            timeout=15,
        )
        if upd.status_code == 200:
            st.success(f"{selected_ticket} updated to **{new_status}**!")
            st.rerun()
        else:
            st.error(f"Update failed ({upd.status_code}): {upd.text}")

except requests.exceptions.ConnectionError:
    st.warning("Cannot reach FastAPI backend. Start it with: `python -m uvicorn backend.main:app --reload`")
except Exception as e:
    st.error(f"Error loading staff console: {e}")
