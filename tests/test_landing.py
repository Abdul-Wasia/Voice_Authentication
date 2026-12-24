from pathlib import Path

from streamlit.testing.v1 import AppTest


def test_account_navigation(tmp_path, monkeypatch):
    monkeypatch.setenv("VOICE_AUTH_DB", str(tmp_path / "ui.sqlite"))
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=30).run()
    assert not app.exception
    app.button[0].click().run()
    assert app.error[0].value == "Enter both your User ID and password."

    app.radio(key="access_mode").set_value("Create account").run()
    assert app.text_input[0].label == "Full name"
    # Start at the completion screen without requiring an actual microphone.
    app.session_state["signup_step"] = "done"
    app.session_state["signup_user_id"] = "user_001"
    app.run().button[0].click().run()
    assert not app.exception
    assert app.radio(key="access_mode").value == "Sign in"
    assert app.text_input[0].label == "User ID"
    assert "signup_user_id" not in app.session_state

    app.radio(key="access_mode").set_value("Administrator").run()
    assert not app.exception
    assert "Create one from the command line" in app.info[0].value


def test_multiple_consecutive_password_attempts_allowed(tmp_path, monkeypatch):
    from authentication.passwords import hash_password
    from database.database import DatabaseManager

    db_path = tmp_path / "ui_retries.sqlite"
    monkeypatch.setenv("VOICE_AUTH_DB", str(db_path))
    db = DatabaseManager(db_path=db_path)
    db.create_user(
        user_id="user_001",
        name="Test User",
        folder_name="user_001_test",
        profile_path=str(tmp_path / "user_001_test"),
        password_hash=hash_password("correct-pass-123"),
    )

    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=30).run()
    for _ in range(6):
        app.text_input[0].set_value("user_001")
        app.text_input[1].set_value("wrong-pass")
        app.button[0].click().run()
        assert not app.exception
        assert "wait" not in app.error[0].value.lower()
        assert app.error[0].value == "Invalid user ID or password."

    app.text_input[0].set_value("user_001")
    app.text_input[1].set_value("correct-pass-123")
    app.button[0].click().run()
    assert not app.exception
    assert app.session_state["login_stage"] == "voice"
