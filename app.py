from __future__ import annotations

import os
import subprocess
import sys

# Streamlit also executes this file as __main__. Check its context before
# launching, while allowing bare Python to bootstrap the project environment.
def _inside_streamlit() -> bool:
    if "streamlit" not in sys.modules:
        return False
    from streamlit.runtime.scriptrunner import get_script_run_ctx
    return get_script_run_ctx() is not None


if __name__ == "__main__" and not _inside_streamlit():
    project_root = os.path.dirname(os.path.abspath(__file__))
    venv_python = os.path.join(project_root, ".venv", "Scripts", "python.exe")
    raise SystemExit(
        subprocess.call(
            [
                venv_python if os.path.isfile(venv_python) else sys.executable,
                "-m",
                "streamlit",
                "run",
                os.path.abspath(__file__),
            ],
            cwd=project_root,
        )
    )

import streamlit as st

from authentication.session import SessionManager
from database.database import DatabaseManager
from ui.landing import render_landing
from ui.theme import inject_global_styles

st.set_page_config(page_title="Voice Authentication System", page_icon="🎙️", layout="wide")

db = DatabaseManager()
session = SessionManager(db)

record = session.get(st.session_state)
inject_global_styles(show_sidebar=bool(record))

if not record:
    render_landing(db, session)
    st.stop()

role = record["role"]
subject = record["subject_id"]

if role == "user":
    login_result = st.session_state.pop("voice_login_result", None)
    if login_result:
        st.success(
            f"Voice match score: {login_result['score'] * 100:.1f}% "
            f"(required ≥ {login_result['threshold'] * 100:.0f}%, {login_result['model']})"
        )

with st.sidebar:
    st.markdown("## Voice Auth")
    st.markdown(f"**{subject}**")
    st.caption("Administrator" if role == "admin" else "User session")
    if st.button("Log out", use_container_width=True):
        session.logout(st.session_state)
        st.rerun()

if role == "admin":
    pages = [
        st.Page("portals/admin/dashboard.py", title="Dashboard", icon="📊", default=True),
        st.Page("portals/admin/users.py", title="Manage Users", icon="👥"),
        st.Page("portals/admin/history.py", title="Authentication History", icon="🕘"),
        st.Page("portals/admin/attempts.py", title="Login Attempts", icon="🔐"),
        st.Page("portals/admin/security.py", title="Models & Performance", icon="🧪"),
    ]
else:
    pages = [
        st.Page("portals/user/dashboard.py", title="My Profile", icon="👤", default=True),
        st.Page("portals/user/history.py", title="My Login History", icon="🕘"),
        st.Page("portals/user/voice.py", title="Re-enroll Voice", icon="🎙️"),
    ]

navigation = st.navigation(pages)
navigation.run()
