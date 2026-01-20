"""Core data models for the Zoom Meeting Auto-Joiner."""

from dataclasses import dataclass
from datetime import datetime
from typing import Optional, Any


@dataclass
class Meeting:
    """Represents a scheduled Zoom meeting.
    
    Attributes:
        id: Unique identifier for the meeting
        title: Meeting title/name
        start_time: Scheduled start time
        zoom_url: Zoom meeting URL
        password: Optional meeting password
        completed: Whether the meeting has been joined
        permanent: If True, meeting won't be marked as completed (for recurring meetings)
        display_name: Optional custom display name for this specific meeting (overrides global config)
        requires_auth: If True, attempt Zoom account sign-in when joining via browser
    """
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
        """Validate required fields after initialization."""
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


@dataclass
class Config:
    """Configuration settings for the Zoom Auto-Joiner.
    
    Attributes:
        display_name: Name to display when joining meetings
        audio_muted: Whether to join with audio muted
        video_enabled: Whether to join with video enabled
        advance_join_minutes: Minutes before meeting start to join
        auto_start: Whether to start monitoring on system boot
        join_method: Preferred join method ('auto', 'app', 'browser')
    """
    display_name: str
    audio_muted: bool = True
    video_enabled: bool = False
    advance_join_minutes: int = 2
    auto_start: bool = False
    join_method: str = "auto"
    
    def __post_init__(self):
        """Validate required fields after initialization."""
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



@dataclass
class ActiveMeeting:
    """Represents a currently active meeting session.
    
    Attributes:
        meeting_id: Unique identifier for the meeting
        title: Meeting title/name
        join_time: Timestamp when the meeting was joined
        join_method: Method used to join ('native' or 'browser')
        process_id: Process ID for native Zoom client (if applicable)
        browser_driver: Selenium WebDriver instance (if applicable)
        permanent: Whether this is a permanent/recurring meeting
    """
    meeting_id: str
    title: str
    join_time: datetime
    join_method: str
    process_id: Optional[int] = None
    browser_driver: Optional[Any] = None
    permanent: bool = False
    
    def __post_init__(self):
        """Validate required fields after initialization."""
        if not self.meeting_id:
            raise ValueError("ActiveMeeting meeting_id cannot be empty")
        if not self.title:
            raise ValueError("ActiveMeeting title cannot be empty")
        if not isinstance(self.join_time, datetime):
            raise TypeError("ActiveMeeting join_time must be a datetime object")
        if self.join_method not in ("native", "browser"):
            raise ValueError("ActiveMeeting join_method must be 'native' or 'browser'")


@dataclass
class MeetingHistoryEntry:
    """Represents a completed meeting in history.
    
    Attributes:
        meeting_id: Unique identifier for the meeting
        title: Meeting title/name
        join_time: Timestamp when the meeting was joined
        end_time: Timestamp when the meeting ended
        duration_minutes: Duration of the meeting in minutes
        join_method: Method used to join ('native' or 'browser')
        end_reason: Reason for meeting end ('normal', 'crash', 'timeout', 'unknown')
    """
    meeting_id: str
    title: str
    join_time: datetime
    end_time: datetime
    duration_minutes: float
    join_method: str
    end_reason: str = "normal"
    
    def __post_init__(self):
        """Validate required fields after initialization."""
        if not self.meeting_id:
            raise ValueError("MeetingHistoryEntry meeting_id cannot be empty")
        if not self.title:
            raise ValueError("MeetingHistoryEntry title cannot be empty")
        if not isinstance(self.join_time, datetime):
            raise TypeError("MeetingHistoryEntry join_time must be a datetime object")
        if not isinstance(self.end_time, datetime):
            raise TypeError("MeetingHistoryEntry end_time must be a datetime object")
        if self.end_time < self.join_time:
            raise ValueError("MeetingHistoryEntry end_time cannot be before join_time")
        if self.duration_minutes < 0:
            raise ValueError("MeetingHistoryEntry duration_minutes cannot be negative")
        if self.join_method not in ("native", "browser"):
            raise ValueError("MeetingHistoryEntry join_method must be 'native' or 'browser'")
        if self.end_reason not in ("normal", "crash", "timeout", "unknown"):
            raise ValueError("MeetingHistoryEntry end_reason must be 'normal', 'crash', 'timeout', or 'unknown'")
