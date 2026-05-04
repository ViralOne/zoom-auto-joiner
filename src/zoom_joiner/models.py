"""Core data models for the Zoom Meeting Auto-Joiner."""

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional, Any


def _ensure_aware(dt: datetime) -> datetime:
    """Ensure a datetime is timezone-aware (default to local tz)."""
    if dt.tzinfo is None:
        return dt.astimezone()
    return dt


@dataclass
class Meeting:
    """Represents a scheduled Zoom meeting."""
    id: str
    title: str
    start_time: datetime
    zoom_url: str
    password: str | None = None
    completed: bool = False
    permanent: bool = False
    display_name: str | None = None
    requires_auth: bool = False

    def __post_init__(self):
        if not self.id:
            raise ValueError("Meeting id cannot be empty")
        if not self.title:
            raise ValueError("Meeting title cannot be empty")
        if not self.start_time:
            raise ValueError("Meeting start_time is required")
        if not self.zoom_url:
            raise ValueError("Meeting zoom_url cannot be empty")
        if not isinstance(self.start_time, datetime):
            raise TypeError("Meeting start_time must be a datetime object")
        self.start_time = _ensure_aware(self.start_time)

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'title': self.title,
            'start_time': self.start_time.isoformat(),
            'zoom_url': self.zoom_url,
            'password': self.password,
            'completed': self.completed,
            'permanent': self.permanent,
            'display_name': self.display_name,
            'requires_auth': self.requires_auth,
        }

    @classmethod
    def from_dict(cls, data: dict) -> 'Meeting':
        start_time = data.get('start_time')
        if isinstance(start_time, str):
            start_time = datetime.fromisoformat(start_time)
        return cls(
            id=data.get('id', ''),
            title=data.get('title', ''),
            start_time=start_time,
            zoom_url=data.get('zoom_url', ''),
            password=data.get('password'),
            completed=data.get('completed', False),
            permanent=data.get('permanent', False),
            display_name=data.get('display_name'),
            requires_auth=data.get('requires_auth', False),
        )


@dataclass
class Config:
    """Configuration settings for the Zoom Auto-Joiner."""
    display_name: str
    audio_muted: bool = True
    video_enabled: bool = False
    advance_join_minutes: int = 2
    auto_start: bool = False
    join_method: str = "auto"

    def __post_init__(self):
        if not self.display_name:
            raise ValueError("Config display_name cannot be empty")
        if not isinstance(self.audio_muted, bool):
            raise TypeError("Config audio_muted must be a boolean")
        if not isinstance(self.video_enabled, bool):
            raise TypeError("Config video_enabled must be a boolean")
        if not isinstance(self.advance_join_minutes, int):
            raise TypeError("Config advance_join_minutes must be an integer")
        if self.advance_join_minutes < 0:
            raise ValueError("Config advance_join_minutes cannot be negative")
        if not isinstance(self.auto_start, bool):
            raise TypeError("Config auto_start must be a boolean")
        if self.join_method not in ("auto", "app", "browser"):
            raise ValueError("Config join_method must be 'auto', 'app', or 'browser'")

    def to_dict(self) -> dict:
        return {
            'display_name': self.display_name,
            'audio_muted': self.audio_muted,
            'video_enabled': self.video_enabled,
            'advance_join_minutes': self.advance_join_minutes,
            'auto_start': self.auto_start,
            'join_method': self.join_method,
        }

    @classmethod
    def from_dict(cls, data: dict) -> 'Config':
        return cls(
            display_name=data.get('display_name', 'Zoom User'),
            audio_muted=data.get('audio_muted', True),
            video_enabled=data.get('video_enabled', False),
            advance_join_minutes=data.get('advance_join_minutes', 2),
            auto_start=data.get('auto_start', False),
            join_method=data.get('join_method', 'auto'),
        )


@dataclass
class ActiveMeeting:
    """Represents a currently active meeting session."""
    meeting_id: str
    title: str
    join_time: datetime
    join_method: str
    process_id: Optional[int] = None
    browser_driver: Optional[Any] = None
    permanent: bool = False

    def __post_init__(self):
        if not self.meeting_id:
            raise ValueError("ActiveMeeting meeting_id cannot be empty")
        if not self.title:
            raise ValueError("ActiveMeeting title cannot be empty")
        if not isinstance(self.join_time, datetime):
            raise TypeError("ActiveMeeting join_time must be a datetime object")
        if self.join_method not in ("native", "browser"):
            raise ValueError("ActiveMeeting join_method must be 'native' or 'browser'")
        self.join_time = _ensure_aware(self.join_time)


@dataclass
class MeetingHistoryEntry:
    """Represents a completed meeting in history."""
    meeting_id: str
    title: str
    join_time: datetime
    end_time: datetime
    duration_minutes: float
    join_method: str
    end_reason: str = "normal"

    def __post_init__(self):
        if not self.meeting_id:
            raise ValueError("MeetingHistoryEntry meeting_id cannot be empty")
        if not self.title:
            raise ValueError("MeetingHistoryEntry title cannot be empty")
        if not isinstance(self.join_time, datetime):
            raise TypeError("MeetingHistoryEntry join_time must be a datetime object")
        if not isinstance(self.end_time, datetime):
            raise TypeError("MeetingHistoryEntry end_time must be a datetime object")
        self.join_time = _ensure_aware(self.join_time)
        self.end_time = _ensure_aware(self.end_time)
        if self.end_time < self.join_time:
            raise ValueError("MeetingHistoryEntry end_time cannot be before join_time")
        if self.duration_minutes < 0:
            raise ValueError("MeetingHistoryEntry duration_minutes cannot be negative")
        if self.join_method not in ("native", "browser"):
            raise ValueError("MeetingHistoryEntry join_method must be 'native' or 'browser'")
        if self.end_reason not in ("normal", "crash", "timeout", "unknown"):
            raise ValueError("MeetingHistoryEntry end_reason must be 'normal', 'crash', 'timeout', or 'unknown'")

    def to_dict(self) -> dict:
        return {
            'meeting_id': self.meeting_id,
            'title': self.title,
            'join_time': self.join_time.isoformat(),
            'end_time': self.end_time.isoformat(),
            'duration_minutes': self.duration_minutes,
            'join_method': self.join_method,
            'end_reason': self.end_reason,
        }

    @classmethod
    def from_dict(cls, data: dict) -> 'MeetingHistoryEntry':
        return cls(
            meeting_id=data['meeting_id'],
            title=data['title'],
            join_time=datetime.fromisoformat(data['join_time']),
            end_time=datetime.fromisoformat(data['end_time']),
            duration_minutes=data['duration_minutes'],
            join_method=data['join_method'],
            end_reason=data.get('end_reason', 'normal'),
        )
