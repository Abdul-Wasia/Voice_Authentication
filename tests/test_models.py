import numpy as np
import pytest

from models.speaker_verification import SpeakerVerifier


def test_mfcc_models_always_available():
    assert SpeakerVerifier.model_available("mfcc_cosine") is True
    assert SpeakerVerifier.model_available("mfcc_svm") is True


def test_per_model_thresholds_are_sane():
    for model_name in ("resemblyzer", "ecapa_tdnn", "mfcc_svm", "mfcc_cosine"):
        assert SpeakerVerifier.model_threshold(model_name) == 0.80


def test_cosine_models_apply_the_80_percent_threshold():
    verifier = SpeakerVerifier()
    sample = np.array([1.0, 0.0], dtype=np.float32)
    reference = np.array([0.8, 0.6], dtype=np.float32)

    mfcc = verifier.verify(sample, reference, "mfcc_cosine")
    pretrained = verifier.verify(sample, reference, "resemblyzer")

    assert np.isclose(mfcc["score"], 0.8)
    assert np.isclose(pretrained["score"], 0.8)
    assert mfcc["accepted"] is True
    assert pretrained["accepted"] is True
    assert mfcc["threshold"] == pretrained["threshold"] == 0.80


@pytest.mark.parametrize("margin, accepted", [(0.6, True), (0.599, False)])
def test_svm_model_applies_the_80_percent_threshold(margin, accepted):
    class MockSvm:
        def decision_function(self, _sample):
            return np.array([margin])

    decision = SpeakerVerifier().verify(
        np.ones(40, dtype=np.float32),
        np.ones(40, dtype=np.float32),
        "mfcc_svm",
        svm_model=MockSvm(),
    )

    assert decision["threshold"] == 0.80
    assert decision["accepted"] is accepted


def test_embedding_is_self_similar():
    verifier = SpeakerVerifier(threshold=0.75)
    t = np.linspace(0, 1.0, 16000, endpoint=False)
    audio = (0.5 * np.sin(2 * np.pi * 220 * t)).astype(np.float32)
    vector = verifier.embed(audio, 16000, "mfcc_cosine")
    assert vector.size == 40
    assert abs(verifier.cosine_similarity(vector, vector) - 1.0) < 1e-6


def test_pretrained_reference_mismatch_is_rejected():
    verifier = SpeakerVerifier(threshold=0.75)
    sample = np.ones(192, dtype=np.float32)
    wrong = np.ones(40, dtype=np.float32)
    decision = verifier.verify(sample, wrong, "ecapa_tdnn")
    assert decision["accepted"] is False
    assert decision["score"] is None


def test_missing_svm_classifier_does_not_report_a_fake_score():
    verifier = SpeakerVerifier(threshold=0.75)

    decision = verifier.verify(
        np.ones(40, dtype=np.float32),
        np.ones(40, dtype=np.float32),
        "mfcc_svm",
    )

    assert decision["accepted"] is False
    assert decision["score"] is None


def test_pretrained_rejects_different_voice():
    verifier = SpeakerVerifier(threshold=0.75)
    if not verifier.model_available("resemblyzer"):
        return
    sample_rate = 16000
    t = np.linspace(0, 3.0, 3 * sample_rate, endpoint=False)
    reference = verifier.embed((0.4 * np.sin(2 * np.pi * 150 * t)).astype(np.float32), sample_rate, "resemblyzer")
    other = verifier.embed((0.4 * np.sin(2 * np.pi * 900 * t)).astype(np.float32), sample_rate, "resemblyzer")
    decision = verifier.verify(other, reference, "resemblyzer", threshold=0.80)
    assert decision["accepted"] is False
