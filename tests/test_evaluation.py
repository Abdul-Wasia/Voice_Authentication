from evaluation.metrics import summarize_auth_history


def test_summarize_auth_history_groups_attempts_and_success_rate():
    summary = summarize_auth_history(
        [
            {"model_name": "mfcc_svm", "result": "SUCCESS"},
            {"model_name": "mfcc_svm", "result": "FAILURE"},
            {"model_name": "resemblyzer", "result": "SUCCESS"},
            {"model_name": None, "result": "FAILURE"},
        ]
    )

    assert summary == [
        {
            "model": "Unknown",
            "attempts": 1,
            "successful": 0,
            "failed": 1,
            "success_rate_percent": 0.0,
        },
        {
            "model": "mfcc_svm",
            "attempts": 2,
            "successful": 1,
            "failed": 1,
            "success_rate_percent": 50.0,
        },
        {
            "model": "resemblyzer",
            "attempts": 1,
            "successful": 1,
            "failed": 0,
            "success_rate_percent": 100.0,
        },
    ]


def test_summarize_auth_history_is_empty_without_attempts():
    assert summarize_auth_history([]) == []
