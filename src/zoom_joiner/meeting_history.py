"""Meeting history management for tracking completed meetings."""

import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import List

from .models import MeetingHistoryEntry
from .logger import get_logger


class MeetingHistory:
    """Manages meeting history storage and retrieval."""

    def __init__(self, history_file: Path):
        self.history_file = history_file
        self._entries: List[MeetingHistoryEntry] = []
        self.logger = get_logger()
        self.history_file.parent.mkdir(parents=True, exist_ok=True)
        self._load_from_disk()

    def add_entry(self, entry: MeetingHistoryEntry) -> None:
        self._entries.append(entry)
        self._save_to_disk()
        self.logger.info(f"Added history entry for '{entry.title}' (duration: {entry.duration_minutes:.1f}m)")

    def get_recent(self, days: int = 7) -> List[MeetingHistoryEntry]:
        cutoff = datetime.now().astimezone() - timedelta(days=days)
        entries = [e for e in self._entries if e.join_time >= cutoff]
        entries.sort(key=lambda e: e.join_time, reverse=True)
        return entries

    def get_by_title(self, title: str) -> List[MeetingHistoryEntry]:
        title_lower = title.lower()
        entries = [e for e in self._entries if title_lower in e.title.lower()]
        entries.sort(key=lambda e: e.join_time, reverse=True)
        return entries

    def _load_from_disk(self) -> None:
        if not self.history_file.exists():
            return
        try:
            with open(self.history_file, 'r') as f:
                data = json.load(f)
            self._entries = []
            for entry_data in data.get('entries', []):
                try:
                    self._entries.append(MeetingHistoryEntry.from_dict(entry_data))
                except (KeyError, ValueError, TypeError) as e:
                    self.logger.warning(f"Skipping invalid history entry: {e}")
            self.logger.info(f"Loaded {len(self._entries)} history entries")
        except json.JSONDecodeError as e:
            self.logger.error(f"Failed to parse history file: {e}")
            self._entries = []
        except Exception as e:
            self.logger.error(f"Error loading history: {e}")
            self._entries = []

    def _save_to_disk(self) -> None:
        try:
            data = {'entries': [e.to_dict() for e in self._entries]}
            with open(self.history_file, 'w') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            self.logger.error(f"Failed to save history to disk: {e}")
