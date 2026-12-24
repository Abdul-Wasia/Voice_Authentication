"""Persistent, system-wide voice match policy (whole percentages in storage)."""

from database.database import DatabaseManager
from models.speaker_verification import SIMILARITY_THRESHOLD

SETTING = "voice_match_threshold_percent"
MIN_PERCENT = 1
MAX_PERCENT = 100
DEFAULT_PERCENT = round(100 * SIMILARITY_THRESHOLD)


def get_threshold_percent(db: DatabaseManager) -> int:
    try:
        percent = int(db.get_app_setting(SETTING, str(DEFAULT_PERCENT)))
    except (TypeError, ValueError):
        return DEFAULT_PERCENT
    return percent if MIN_PERCENT <= percent <= MAX_PERCENT else DEFAULT_PERCENT


def set_threshold_percent(db: DatabaseManager, percent: int) -> None:
    if type(percent) is not int or not MIN_PERCENT <= percent <= MAX_PERCENT:
        raise ValueError("Enter a whole percentage between 1 and 100.")
    db.set_app_setting(SETTING, str(percent))
