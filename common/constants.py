"""Shared constants and punctuality rules across Backend, AI, and Camera services."""

# Punctuality thresholds (in minutes)
ON_TIME_GRACE_MINUTES = 5
LATE_START_MAX_MINUTES = 15
EARLY_END_THRESHOLD_MINUTES = 5
REQUIRED_PRESENCE_RATIO = 0.75  # 75% presence requirement

# Class Start & End Statuses
STATUS_AWAITING = "Awaiting teacher"
STATUS_STARTED_ON_TIME = "Started on time"
STATUS_LATE_START = "Late start"
STATUS_NOT_ATTENDED = "Not attended"
STATUS_IN_PROGRESS = "In progress"
STATUS_ENDED_ON_TIME = "Ended on time"
STATUS_ENDED_EARLY = "Ended early"
STATUS_NO_DATA = "No data"

# Confidence Color Coding Rules
def get_confidence_color(confidence_pct: float | None) -> str:
    if confidence_pct is None:
        return "Gray"
    if confidence_pct >= 90.0:
        return "Green"
    if confidence_pct >= 70.0:
        return "Yellow"
    return "Red"
