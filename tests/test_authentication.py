import json
from pathlib import Path

import numpy as np
import pytest

from authentication.registration import RegistrationManager
from authentication.login import LoginManager
from database.database import DatabaseManager


def _synthetic_recording(index, duration):
    sample_rate = 16000
    t = np.linspace(0, duration, int(sample_rate * duration), endpoint=False)
    # Add harmonics to make it more speech-like for VAD/SNR estimation
    audio = (
        0.5 * np.sin(2 * np.pi * (180 + index * 10) * t)
        + 0.2 * np.sin(2 * np.pi * (360 + index * 20) * t)
        + 0.1 * np.sin(2 * np.pi * (540 + index * 30) * t)
    ).astype(np.float32)
    return audio, sample_rate


def test_registration_creates_user_folder(tmp_path):
    manager = RegistrationManager(
        root_dir=tmp_path / "voice_profiles",
        db_manager=DatabaseManager(db_path=tmp_path / "voice_auth.db"),
    )
    result = manager.register_user(
        user_id="user_001",
        name="Test User",
        sample_count=3,
        duration=1.5,
        default_model="mfcc_cosine",
        recording_factory=_synthetic_recording,
    )
    assert result["user_id"] == "user_001"
    profile_dir = Path(result["folder_path"])
    assert (profile_dir / "raw").exists()
    assert (profile_dir / "processed").exists()
    assert (profile_dir / "profiles").exists()
    assert (profile_dir / "user_profile.json").exists()
    metadata = json.loads((profile_dir / "user_profile.json").read_text(encoding="utf-8"))
    assert metadata["noise_reduction_prop_decrease"] == 0.3


def test_registration_uses_admin_selected_model(tmp_path):
    db = DatabaseManager(db_path=tmp_path / "voice_auth.db")
    db.set_app_setting("default_voice_model", "mfcc_svm")
    manager = RegistrationManager(root_dir=tmp_path / "voice_profiles", db_manager=db)

    result = manager.register_user(
        user_id="user_selected",
        name="Selected Model User",
        sample_count=3,
        duration=1.5,
        password="password123",
        recording_factory=_synthetic_recording,
    )

    user = db.get_user_by_id("user_selected")
    assert user["default_model"] == "mfcc_svm"
    assert (Path(result["folder_path"]) / "profiles" / "svm" / "svm_model.pkl").exists()


def test_login_prefers_stronger_embedding_over_saved_mfcc(tmp_path, monkeypatch):
    profile_dir = tmp_path / "profile"
    profile_dir.mkdir()
    (profile_dir / "user_profile.json").write_text(
        json.dumps(
            {
                "reference_centroid": [1.0, 0.0],
                "reference_embeddings": {"resemblyzer": [1.0] * 256},
            }
        ),
        encoding="utf-8",
    )
    login = LoginManager(db_manager=DatabaseManager(db_path=tmp_path / "voice_auth.db"))
    monkeypatch.setattr(login.verifier, "model_available", lambda _name: True)

    assert login._select_model(profile_dir, "mfcc_cosine") == "resemblyzer"


def test_registration_rejects_unavailable_admin_model(tmp_path, monkeypatch):
    db = DatabaseManager(db_path=tmp_path / "voice_auth.db")
    db.set_app_setting("default_voice_model", "resemblyzer")
    manager = RegistrationManager(root_dir=tmp_path / "voice_profiles", db_manager=db)
    monkeypatch.setattr(
        "authentication.registration.SpeakerVerifier.model_available",
        staticmethod(lambda _name: False),
    )

    with pytest.raises(ValueError, match="not available"):
        manager.register_user(
            user_id="user_unavailable",
            name="Unavailable Model User",
            sample_count=3,
            duration=1.5,
            recording_factory=_synthetic_recording,
        )


def test_legacy_profile_keeps_its_noise_reduction_setting(tmp_path):
    profile_dir = tmp_path / "legacy_profile"
    profile_dir.mkdir()
    (profile_dir / "user_profile.json").write_text("{}", encoding="utf-8")

    reducer = LoginManager._noise_reducer_for_profile(profile_dir)
    assert reducer.prop_decrease == 0.8


def test_login_rejects_unknown_user():
    db = DatabaseManager(db_path=Path("data") / "voice_auth_test.db")
    login = LoginManager(db)
    result = login.authenticate(user_id="user_missing", audio=np.ones(1600, dtype=np.float32), threshold=0.75)
    assert result["authenticated"] is False


def test_login_does_not_report_a_score_without_a_voice_profile(tmp_path):
    db = DatabaseManager(db_path=tmp_path / "voice_auth.db")
    db.create_user(
        "user_without_profile",
        "User Without Profile",
        "missing",
        str(tmp_path / "missing_profile"),
    )
    login = LoginManager(db)

    result = login.authenticate_voice_only("user_without_profile", audio=np.ones(1600, dtype=np.float32))

    assert result["authenticated"] is False
    assert result["score"] is None
    assert "voice profile is unavailable" in result["reason"]


def test_unavailable_pretrained_model_returns_friendly_reason(tmp_path, monkeypatch):
    profile_dir = tmp_path / "voice_profiles" / "user_model_user"
    profile_dir.mkdir(parents=True)
    (profile_dir / "user_profile.json").write_text("{}", encoding="utf-8")
    db = DatabaseManager(db_path=tmp_path / "voice_auth.db")
    db.create_user("user_model", "Model User", profile_dir.name, str(profile_dir))
    login = LoginManager(db)

    class PassThroughNoiseReducer:
        def reduce_noise(self, audio, _sample_rate):
            return audio

    def unavailable_embed(*_args):
        raise RuntimeError("Model 'resemblyzer' is not available in this environment.")

    monkeypatch.setattr(login, "_select_model", lambda _profile_dir, _requested: "resemblyzer")
    monkeypatch.setattr(login.verifier, "model_available", lambda _model_name: True)
    monkeypatch.setattr(
        login.preprocessor, "preprocess_audio", lambda audio, *_args: audio
    )
    monkeypatch.setattr(
        login, "_noise_reducer_for_profile", lambda _profile_dir: PassThroughNoiseReducer()
    )
    monkeypatch.setattr(login.verifier, "embed", unavailable_embed)

    result = login.authenticate_voice_only(
        "user_model", audio=np.ones(1600, dtype=np.float32)
    )

    assert result["score"] is None
    assert "temporarily unavailable" in result["reason"]
    assert "resemblyzer" not in result["reason"]
    assert "environment" not in result["reason"]


def _register_user(tmp_path, password="password123"):
    manager = RegistrationManager(
        root_dir=tmp_path / "voice_profiles",
        db_manager=DatabaseManager(db_path=tmp_path / "voice_auth.db"),
    )
    manager.register_user(
        user_id="user_001",
        name="Test User",
        sample_count=3,
        duration=1.5,
        default_model="mfcc_cosine",
        password=password,
        recording_factory=_synthetic_recording,
    )
    return manager


def test_registration_stores_hashed_password(tmp_path):
    manager = _register_user(tmp_path)
    user = manager.db.get_user_by_id("user_001")
    assert user["password_hash"] and user["password_hash"].startswith("$2")
    assert user["password_hash"] != "password123"
    assert user["role"] == "user"


def test_password_only_verification(tmp_path):
    manager = _register_user(tmp_path)
    login = LoginManager(manager.db)
    assert login.verify_password_only("user_001", "password123")["ok"] is True
    assert login.verify_password_only("user_001", "wrong-password")["ok"] is False


def test_login_requires_correct_password(tmp_path):
    manager = _register_user(tmp_path)
    login = LoginManager(manager.db)
    audio, _ = _synthetic_recording(1, 1.5)
    result = login.authenticate(user_id="user_001", password="wrong-password", audio=audio)
    assert result["authenticated"] is False


def test_full_login_with_password_and_voice(tmp_path):
    manager = _register_user(tmp_path)
    login = LoginManager(manager.db)
    audio, _ = _synthetic_recording(1, 1.5)
    result = login.authenticate(user_id="user_001", password="password123", audio=audio, threshold=0.75)
    assert result["authenticated"] is True


def test_login_rejects_impostor_voice(tmp_path):
    manager = _register_user(tmp_path)
    login = LoginManager(manager.db)
    sample_rate = 16000
    t = np.linspace(0, 1.5, int(sample_rate * 1.5), endpoint=False)
    impostor = (
        0.5 * np.sin(2 * np.pi * 900 * t)
        + 0.2 * np.sin(2 * np.pi * 1800 * t)
        + 0.1 * np.sin(2 * np.pi * 2700 * t)
    ).astype(np.float32)
    result = login.authenticate(user_id="user_001", password="password123", audio=impostor)
    assert result["authenticated"] is False
    assert result["score"] is not None


def test_saved_policy_controls_next_voice_check(tmp_path, monkeypatch):
    from authentication.threshold import set_threshold_percent

    manager = _register_user(tmp_path)
    login = LoginManager(manager.db)
    admin_db = DatabaseManager(db_path=tmp_path / "voice_auth.db")
    audio, _ = _synthetic_recording(1, 1.5)
    monkeypatch.setattr(login, "_select_model", lambda *_: "mfcc_cosine")
    monkeypatch.setattr(login.verifier, "cosine_similarity", lambda *_: 0.82)
    for percent, expected in [(85, False), (82, True)]:
        set_threshold_percent(admin_db, percent)
        result = login.authenticate_voice_only("user_001", audio=audio)
        assert result["threshold"] == percent / 100
        assert result["authenticated"] is expected


def test_registration_auto_selects_strong_model(tmp_path):
    from models.speaker_verification import SpeakerVerifier

    manager = RegistrationManager(
        root_dir=tmp_path / "voice_profiles",
        db_manager=DatabaseManager(db_path=tmp_path / "voice_auth.db"),
    )
    manager.register_user(
        user_id="user_auto",
        name="Auto User",
        sample_count=3,
        duration=1.5,
        password="password123",
        recording_factory=_synthetic_recording,
    )
    user = manager.db.get_user_by_id("user_auto")
    if SpeakerVerifier.model_available("resemblyzer"):
        assert user["default_model"] == "resemblyzer"
