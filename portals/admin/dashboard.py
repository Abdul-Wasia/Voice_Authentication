"""Admin portal: system overview."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from authentication.threshold import MAX_PERCENT, MIN_PERCENT, get_threshold_percent, set_threshold_percent
from database.database import DatabaseManager
from ui.guards import guard
from ui.theme import hero

db = DatabaseManager()
guard("admin", db)

hero("Admin Dashboard", "System-wide overview of accounts and authentication activity.")

users = db.get_all_users()
logs = db.get_auth_history()
attempts = db.recent_login_attempts(limit=500)

total = len(users)
active = sum(1 for u in users if int(u.get("is_active") or 0))
success = sum(1 for row in logs if str(row.get("result")).upper() == "SUCCESS")
failure = len(logs) - success
rate_limited = sum(1 for a in attempts if a.get("reason") == "rate_limited")

cols = st.columns(5)
cols[0].metric("Registered users", total)
cols[1].metric("Active users", active)
cols[2].metric("Successful logins", success)
cols[3].metric("Failed logins", failure)
cols[4].metric("Rate-limited events", rate_limited)

st.subheader("Voice match policy")
current = get_threshold_percent(db)
with st.form("voice_match_policy"):
    percent = st.number_input("Minimum voice match (%)", min_value=MIN_PERCENT, max_value=MAX_PERCENT,
                              value=current, step=1, key="admin_match_percent",
                              help="A higher threshold requires a closer match. A lower one can admit more incorrect matches.")
    save_policy = st.form_submit_button("Save threshold", type="primary")
if save_policy:
    set_threshold_percent(db, percent)
    current = percent
    st.success(f"Voice match threshold saved: {current}%.")
st.caption(f"Active threshold: {current}%. Applies to the next voice check for all users and models.")

st.subheader("Recent authentication events")
if logs:
    frame = pd.DataFrame(logs)[["timestamp", "user_id", "result", "score", "model_name"]]
    frame = frame.rename(
        columns={"timestamp": "Time", "user_id": "User ID", "result": "Result", "score": "Score", "model_name": "Model"}
    )
    st.dataframe(frame.head(25), use_container_width=True, hide_index=True)
else:
    st.info("No authentication events recorded yet.")
