"""Enumerations of the Common Types package (SRDS Table 5.6).

Internal values are exactly the approved values. Readable labels are for the
user interface only and must never be stored.
"""
from enum import Enum


class RollStatus(str, Enum):
    Registered = "Registered"
    InInspection = "InInspection"
    Inspected = "Inspected"
    Stored = "Stored"
    Disposed = "Disposed"


class InspectionStatus(str, Enum):
    Ready = "Ready"
    Running = "Running"
    Ended = "Ended"
    Cancelled = "Cancelled"


class StopReason(str, Enum):
    Finished = "Finished"
    StoppedEarly = "StoppedEarly"


class ResultStatus(str, Enum):
    Accepted = "Accepted"
    Rejected = "Rejected"
    NeedsReview = "NeedsReview"
    Incomplete = "Incomplete"


class Decision(str, Enum):
    Accept = "Accept"
    Reject = "Reject"


class Severity(str, Enum):
    Minor = "Minor"
    Major = "Major"
    Critical = "Critical"


class AlertType(str, Enum):
    CameraProblem = "CameraProblem"
    MissedFrames = "MissedFrames"
    PoorImage = "PoorImage"
    EncoderProblem = "EncoderProblem"
    AIError = "AIError"
    SeriousDefect = "SeriousDefect"


class HistoryType(str, Enum):
    Registration = "Registration"
    StatusChange = "StatusChange"
    ResultChange = "ResultChange"
    ReviewDecision = "ReviewDecision"
    PlaceChange = "PlaceChange"


# Inspection statuses that reserve a machine (Machine.hasActiveInspection).
ACTIVE_INSPECTION_STATUSES = (InspectionStatus.Ready, InspectionStatus.Running)

LABELS = {
    "InInspection": "In Inspection",
    "NeedsReview": "Needs Review",
    "StoppedEarly": "Stopped Early",
    "CameraProblem": "Camera Problem",
    "MissedFrames": "Missed Frames",
    "PoorImage": "Poor Image",
    "EncoderProblem": "Encoder Problem",
    "AIError": "AI Error",
    "SeriousDefect": "Serious Defect",
    "StatusChange": "Status Change",
    "ResultChange": "Result Change",
    "ReviewDecision": "Review Decision",
    "PlaceChange": "Place Change",
}


def label(value: str) -> str:
    """Readable UI label for an internal enumeration value."""
    v = value.value if isinstance(value, Enum) else value
    return LABELS.get(v, v)
