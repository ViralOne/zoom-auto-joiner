"""Meeting storage and schedule management."""

import json
import shutil
from datetime import datetime, timedelta
from pathlib import Path
from typing import List

from .models import Meeting
from .parsers import parse_json_schedule, parse_csv_schedule, parse_ics_schedule
from .logger import get_logger


class MeetingStore:
    """Manages the storage and retrieval of scheduled meetings."""

    def __init__(self, storage_path: str | None = None):
        if storage_path:
            self.storage_path = Path(storage_path)
        else:
            self.storage_path = Path.home() / '.zoom-joiner' / 'schedule.json'

        self.meetings: List[Meeting] = []
        self.logger = get_logger()
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)

        if self.storage_path.exists():
            self._load_from_storage()

    def load_schedule(self, file_path: str) -> None:
        """Load a schedule from a file (json/csv/ics)."""
        file_path_obj = Path(file_path)
        if not file_path_obj.exists():
            raise FileNotFoundError(f"Schedule file not found: {file_path}")

        ext = file_path_obj.suffix.lower()
        if ext == '.json':
            meetings = parse_json_schedule(file_path)
        elif ext == '.csv':
            meetings = parse_csv_schedule(file_path)
        elif ext == '.ics':
            meetings = parse_ics_schedule(file_path)
        else:
            raise ValueError(f"Unsupported schedule format: {ext}")

        for meeting in meetings:
            self.add_meeting(meeting)
        self._save_to_storage()

    def add_meeting(self, meeting: Meeting) -> None:
        """Add a meeting (replaces existing with same ID)."""
        self.meetings = [m for m in self.meetings if m.id != meeting.id]
        self.meetings.append(meeting)
        self._save_to_storage()

    def get_upcoming_meetings(self, within_minutes: int) -> List[Meeting]:
        """Get non-completed meetings starting within the time window."""
        now = datetime.now().astimezone()
        future_cutoff = now + timedelta(minutes=within_minutes)
        past_cutoff = now - timedelta(minutes=5)

        upcoming = [
            m for m in self.meetings
            if not m.completed and past_cutoff <= m.start_time <= future_cutoff
        ]
        upcoming.sort(key=lambda m: m.start_time)
        return upcoming

    def mark_completed(self, meeting_id: str) -> None:
        """Mark a meeting as completed (permanent meetings are skipped)."""
        for meeting in self.meetings:
            if meeting.id == meeting_id:
                if not meeting.permanent:
                    meeting.completed = True
                    self._save_to_storage()
                return
        raise ValueError(f"Meeting not found: {meeting_id}")

    def get_all_meetings(self) -> List[Meeting]:
        return sorted(self.meetings, key=lambda m: m.start_time)

    def clear_past_meetings(self) -> None:
        """Remove completed non-permanent meetings whose start_time is in the past."""
        now = datetime.now().astimezone()
        self.meetings = [
            m for m in self.meetings
            if m.permanent or m.start_time >= now or not m.completed
        ]
        self._save_to_storage()

    def clear_all_meetings(self) -> None:
        self.meetings = []
        self._save_to_storage()

    def remove_meeting(self, meeting_id: str) -> None:
        initial_count = len(self.meetings)
        self.meetings = [m for m in self.meetings if m.id != meeting_id]
        if len(self.meetings) == initial_count:
            raise ValueError(f"Meeting not found: {meeting_id}")
        self._save_to_storage()

    def save(self) -> None:
        """Public method to persist current state to disk."""
        self._save_to_storage()

    def _load_from_storage(self) -> None:
        """Load meetings from storage, backing up on corruption."""
        try:
            with open(self.storage_path, 'r') as f:
                data = json.load(f)
            self.meetings = [Meeting.from_dict(m) for m in data.get('meetings', [])]
        except (json.JSONDecodeError, KeyError, ValueError, TypeError) as e:
            self.logger.warning(
                f"Corrupt schedule file ({e}). Backing up to {self.storage_path}.bak"
            )
            backup = self.storage_path.with_suffix('.json.bak')
            shutil.copy2(self.storage_path, backup)
            self.meetings = []

    def _save_to_storage(self) -> None:
        data = {'meetings': [m.to_dict() for m in self.meetings]}
        with open(self.storage_path, 'w') as f:
            json.dump(data, f, indent=2)
