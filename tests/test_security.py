import pytest

from authentication.security import SecurityManager
from authentication.session import AuthError, SessionManager
from database.database import DatabaseManager


def test_unlimited_login_attempts_without_lockout_or_cooldown(tmp_path):
    db = DatabaseManager(db_path=tmp_path / "rate.db")
    security = SecurityManager(db, max_failed_attempts=3, window_minutes=10)
    for _ in range(10):
        security.record_attempt("bob", "user", False, "bad_password")
    assert db.count_recent_failures("bob", "user", window_minutes=10) == 10
    result = security.check_rate_limit("bob", "user")
    assert result["allowed"] is True
    assert security.check_rate_limit("carol", "admin")["allowed"] is True


def test_immediate_retry_allowed_after_voice_or_password_failure(tmp_path):
    db = DatabaseManager(db_path=tmp_path / "cooldown.db")
    security = SecurityManager(db, max_failed_attempts=5, window_minutes=10)
    security.record_attempt("bob", "user", False, "voice_mismatch")
    security.record_attempt("bob", "admin", False, "bad_credentials")

    assert security.check_rate_limit("bob", "user")["allowed"] is True
    assert security.check_rate_limit("bob", "admin")["allowed"] is True


def test_session_role_guard(tmp_path):
    db = DatabaseManager(db_path=tmp_path / "session.db")
    manager = SessionManager(db)
    store = {}
    manager.login(store, "admin1", "admin")
    assert manager.require(store, "admin")["subject_id"] == "admin1"
    with pytest.raises(AuthError):
        manager.require(store, "user")
    manager.logout(store)
    with pytest.raises(AuthError):
        manager.require(store, "admin")


def test_admin_cannot_be_reached_by_user_role(tmp_path):
    db = DatabaseManager(db_path=tmp_path / "rbac.db")
    manager = SessionManager(db)
    store = {}
    manager.login(store, "user1", "user")
    with pytest.raises(AuthError):
        manager.require(store, "admin")
