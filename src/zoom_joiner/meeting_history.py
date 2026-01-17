"""Meeting history management for tracking completed meetings."""

import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import List

from .models import MeetingHistoryEntry
from .logger import get_logger


class MeetingHistory:
    """Manages meeting history storage and retrieval.
    
    Stores completed meeting records in a JSON file, allowing queries
    by date range and meeting title.
    """
    
    def __init__(self, history_file: Path):
        """Initialize the MeetingHistory.
        
        Args:
            history_file: Path to the JSON file for storing history
        """
        self.history_file = history_file
        self._entries: List[MeetingHistoryEntry] = []
        self.logger = get_logger()
        
        # Ensure the directory exists
        self.history_file.parent.mkdir(parents=True, exist_ok=True)
        
        # Load existing history
        self._load_from_disk()
    
    def add_entry(self, entry: MeetingHistoryEntry) -> None:
        """Add a new history entry and persist to disk.
        
        Args:
            entry: The meeting history entry to add
        """
        self._entries.append(entry)
        self._save_to_disk()
        self.logger.info(
            f"Added history entry for '{entry.title}' "
            f"(duration: {entry.duration_minutes:.1f} minutes)"
        )
    
    def get_recent(self, days: int = 7) -> List[MeetingHistoryEntry]:
        """Get history entries from the last N days.
        
        Args:
            days: Number of days to look back (default: 7)
            
        Returns:
            List of meeting history entries from the specified period,
            sorted by join_time (most recent first)
        """
        cutoff_date = datetime.now() - timedelta(days=days)
        recent_entries = [
            entry for entry in self._entries
            if entry.join_time >= cutoff_date
        ]
        # Sort by join_time, most recent first
        recent_entries.sort(key=lambda e: e.join_time, reverse=True)
        return recent_entries
    
    def get_by_title(self, title: str) -> List[MeetingHistoryEntry]:
        """Get all history entries for a specific meeting title.
        
        Performs case-insensitive partial matching.
        
        Args:
            title: Meeting title to search for (partial match)
            
        Returns:
            List of matching meeting history entries,
            sorted by join_time (most recent first)
        """
        title_lower = title.lower()
        matching_entries = [
            entry for entry in self._entries
            if title_lower in entry.title.lower()
        ]
        # Sort by join_time, most recent first
        matching_entries.sort(key=lambda e: e.join_time, reverse=True)
        return matching_entries
    
    def _load_from_disk(self) -> None:
        """Load history from JSON file.
        
        If the file doesn't exist or is invalid, starts with an empty history.
        """
        if not self.history_file.exists():
            self.logger.debug("No existing history file found, starting fresh")
            return
        
        try:
            with open(self.history_file, 'r') as f:
                data = json.load(f)
            
            # Parse entries
            self._entries = []
            for entry_data in data.get('entries', []):
                try:
                    entry = MeetingHistoryEntry(
                        meeting_id=entry_data['meeting_id'],
                        title=entry_data['title'],
                        join_time=datetime.fromisoformat(entry_data['join_time']),
                        end_time=datetime.fromisoformat(entry_data['end_time']),
                        duration_minutes=entry_data['duration_minutes'],
                        join_method=entry_data['join_method'],
                        end_reason=entry_data.get('end_reason', 'normal')
                    )
                    self._entries.append(entry)
                except (KeyError, ValueError, TypeError) as e:
                    self.logger.warning(f"Skipping invalid history entry: {e}")
                    continue
            
            self.logger.info(f"Loaded {len(self._entries)} history entries")
            
        except json.JSONDecodeError as e:
            self.logger.error(f"Failed to parse history file: {e}")
            self._entries = []
        except Exception as e:
            self.logger.error(f"Error loading history: {e}")
            self._entries = []
    
    def _save_to_disk(self) -> None:
        """Save history to JSON file.
        
        Writes all entries to disk in JSON format. If the write fails,
        logs an error but keeps the entries in memory for retry.
        """
        try:
            # Convert entries to dictionaries
            entries_data = []
            for entry in self._entries:
                entry_dict = {
                    'meeting_id': entry.meeting_id,
                    'title': entry.title,
                    'join_time': entry.join_time.isoformat(),
                    'end_time': entry.end_time.isoformat(),
                    'duration_minutes': entry.duration_minutes,
                    'join_method': entry.join_method,
                    'end_reason': entry.end_reason
                }
                entries_data.append(entry_dict)
            
            # Write to file
            data = {'entries': entries_data}
            with open(self.history_file, 'w') as f:
                json.dump(data, f, indent=2)
            
            self.logger.debug(f"Saved {len(self._entries)} history entries to disk")
            
        except Exception as e:
            self.logger.error(f"Failed to save history to disk: {e}")
            # Keep entries in memory for retry on next save
