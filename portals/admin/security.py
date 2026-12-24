"""Admin portal: model availability and evaluation (honest labeling)."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from database.database import DatabaseManager
from evaluation.metrics import summarize_auth_history
from models.speaker_verification import MODEL_PREFERENCE, SpeakerVerifier
from ui.guards import guard
from ui.theme import hero, status_pill

_MODEL_LABELS = {
    "resemblyzer": "Resemblyzer",
    "ecapa_tdnn": "ECAPA-TDNN",
    "mfcc_svm": "MFCC + SVM",
    "mfcc_cosine": "MFCC + cosine",
}

db = DatabaseManager()
guard("admin", db)

hero("Models & Performance", "What is really implemented, and how it is evaluated.")

st.subheader("Verification models")
st.caption("Choose the voice model for new account enrollment. Existing accounts keep their saved model. "
           "MFCC + cosine and MFCC + SVM are always available; pretrained models require their weights.")

if st.button("Download / verify pretrained weights", type="primary"):
    with st.spinner("Loading pretrained models (may download weights)..."):
        st.session_state["model_status"] = SpeakerVerifier.model_status()

st.markdown(f"**MFCC + cosine** — {status_pill('available')}", unsafe_allow_html=True)
st.markdown(f"**MFCC + SVM** — {status_pill('available')}", unsafe_allow_html=True)

status = st.session_state.get("model_status") or SpeakerVerifier.cached_model_status()
for name, state in status.items():
    if name in {"mfcc_svm", "mfcc_cosine"}:
        continue
    st.markdown(f"**{name}** — {status_pill(state)}", unsafe_allow_html=True)

available_models = [
    name for name in MODEL_PREFERENCE
    if str(status.get(name, "")).lower().startswith("available")
]
saved_model = db.get_app_setting("default_voice_model")
if saved_model and saved_model not in available_models:
    st.warning(
        f"The saved default model ({saved_model}) is not currently available. "
        "Choose and save an available model before enrolling new users."
    )

st.markdown("#### Default model for new accounts")
with st.form("default_voice_model_form"):
    current_model = saved_model if saved_model in available_models else available_models[0]
    selected_model = st.selectbox(
        "Voice model",
        available_models,
        index=available_models.index(current_model),
        format_func=lambda name: _MODEL_LABELS[name],
    )
    saved = st.form_submit_button("Save for new accounts", type="primary")
if saved:
    db.set_app_setting("default_voice_model", selected_model)
    st.success(f"New accounts will be enrolled with {selected_model}.")

st.divider()
st.subheader("Model comparison from login history")
st.warning(
    "This compares recorded voice-verification outcomes after password validation. "
    "It shows success rate, not accuracy: the app does not record independent ground-truth speaker labels."
)
comparison = pd.DataFrame(summarize_auth_history(db.get_auth_history()))
if comparison.empty:
    st.info("No voice-verification attempts have been recorded yet.")
else:
    comparison["Model"] = comparison.pop("model").map(
        lambda name: _MODEL_LABELS.get(name, name)
    )
    comparison = comparison.rename(
        columns={
            "attempts": "Attempts",
            "successful": "Successful",
            "failed": "Failed",
            "success_rate_percent": "Success rate (%)",
        }
    )[["Model", "Attempts", "Successful", "Failed", "Success rate (%)"]]
    st.dataframe(comparison, hide_index=True, use_container_width=True)
    st.bar_chart(comparison, x="Model", y="Success rate (%)")
    st.download_button(
        "Export comparison as CSV",
        data=comparison.to_csv(index=False).encode("utf-8"),
        file_name="voice-model-login-comparison.csv",
        mime="text/csv",
    )

st.divider()
st.subheader("Security scope")
st.markdown(
    """
    - Password + voice are both required for user login.
    - Passwords are stored as salted bcrypt hashes; plain-text passwords are never stored.
    - Brute-force attempts are rate-limited per identifier.
    - **Not implemented:** liveness detection and replay/synthetic-voice (anti-spoofing) protection.
    """
)
