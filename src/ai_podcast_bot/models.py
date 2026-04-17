from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from pathlib import Path


class JobStatus(StrEnum):
    IDLE = "idle"
    QUEUED = "queued"
    PROCESSING = "processing"
    DONE = "done"
    FAILED = "failed"


@dataclass(frozen=True)
class ChannelPost:
    text: str
    date: datetime
    url: str | None = None


@dataclass(frozen=True)
class SummaryJob:
    id: int
    user_id: int
    channel: str
    status: JobStatus
    script_text: str | None = None
    audio_path: Path | None = None
    error: str | None = None
