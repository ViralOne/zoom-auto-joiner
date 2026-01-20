"""Meeting storage and schedule management."""

import json
import os
from datetime import datetime, timedelta
from pathlib import Path
from typing import List

from .models import Meeting
from .parsers import parse_json_schedule, parse_csv_schedule, parse_ics_schedule


class MeetingStore:
    """Manages the storage and retrieval of scheduled meetings.
    
    Stores meetings in a JSON file at ~/.zoom-joiner/schedule.json and provides
    methods for loading schedules from various formats, adding meetings, and
    querying upcoming meetings.
    """
    
    def __init__(self, storage_path: str | None = None):
        """Initialize the MeetingStore.
        
        Args:
            storage_path: Optional custom path for schedule storage.
                         Defaults to ~/.zoom-joiner/schedule.json
        """
        if storage_path:
            self.storage_path = Path(storage_path)
        else:
            self.storage_path = Path.home() / '.zoom-joiner' / 'schedule.json'
        
        self.meetings: List[Meeting] = []
        
        # Create directory if it doesn't exist
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Load existing schedule if available
        if self.storage_path.exists():
            self._load_from_storage()
    
    def load_schedule(self, file_path: str) -> None:
        """Load a schedule from a file using the appropriate parser.
        
        Automatically detects the file format based on extension:
        - .json: JSON format
        - .csv: CSV format
        - .ics: ICS calendar format
        
        Args:
            file_path: Path to the schedule file
            
        Raises:
            ValueError: If the file format is not supported
            FileNotFoundError: If the file doesn't exist
        """
        file_path_obj = Path(file_path)
        
        if not file_path_obj.exists():
            raise FileNotFoundError(f"Schedule file not found: {file_path}")
        
        extension = file_path_obj.suffix.lower()
        
        if extension == '.json':
            meetings = parse_json_schedule(file_path)
        elif extension == '.csv':
            meetings = parse_csv_schedule(file_path)
        elif extension == '.ics':
            meetings = parse_ics_schedule(file_path)
        else:
            raise ValueError(f"Unsupported schedule format: {extension}")
        
        # Add all meetings from the file
        for meeting in meetings:
            self.add_meeting(meeting)
        
        # Save to storage
        self._save_to_storage()
    
    def add_meeting(self, meeting: Meeting) -> None:
        """Add a meeting to the schedule.
        
        If a meeting with the same ID already exists, it will be replaced.
        
        Args:
            meeting: Meeting object to add
        """
        # Remove existing meeting with same ID if present
        self.meetings = [m for m in self.meetings if m.id != meeting.id]
        
        # Add the new meeting
        self.meetings.append(meeting)
        
        # Save to storage
        self._save_to_storage()
    
    def get_upcoming_meetings(self, within_minutes: int) -> List[Meeting]:
        """Get meetings that are scheduled to start within the specified time window.
        
        Returns meetings that:
        - Have not been completed
        - Start time is in the future or within the past 5 minutes
        - Start time is within the specified number of minutes from now
        
        Args:
            within_minutes: Time window in minutes from current time
            
        Returns:
            List of upcoming meetings sorted by start time
        """
        now = datetime.now()
        future_cutoff = now + timedelta(minutes=within_minutes)
        past_cutoff = now - timedelta(minutes=5)  # Allow 5 minutes grace period
        
        upcoming = []
        for meeting in self.meetings:
            if meeting.completed:
                continue
            
            if past_cutoff <= meeting.start_time <= future_cutoff:
                upcoming.append(meeting)
        
        # Sort by start time
        upcoming.sort(key=lambda m: m.start_time)
        
        return upcoming
    
    def mark_completed(self, meeting_id: str) -> None:
        """Mark a meeting as completed.
        
        Permanent meetings are never marked as completed.
        
        Args:
            meeting_id: ID of the meeting to mark as completed
            
        Raises:
            ValueError: If no meeting with the given ID exists
        """
        for meeting in self.meetings:
            if meeting.id == meeting_id:
                # Don't mark permanent meetings as completed
                if not meeting.permanent:
                    meeting.completed = True
                    self._save_to_storage()
                return
        
        raise ValueError(f"Meeting not found: {meeting_id}")
    
    def get_all_meetings(self) -> List[Meeting]:
        """Retrieve all meetings in the schedule.
        
        Returns:
            List of all meetings sorted by start time
        """
        # Return a copy sorted by start time
        return sorted(self.meetings, key=lambda m: m.start_time)
    
    def clear_past_meetings(self) -> None:
        """Remove meetings that have already occurred.
        
        Removes meetings where:
        - Start time is more than 24 hours in the past
        """
        now = datetime.now()
        cutoff = now - timedelta(hours=24)
        
        # Keep only meetings that are recent or in the future
        self.meetings = [m for m in self.meetings if m.start_time >= cutoff]
        
        # Save to storage
        self._save_to_storage()
    
    def clear_all_meetings(self) -> None:
        """Remove all meetings from the schedule."""
        self.meetings = []
        self._save_to_storage()
    
    def remove_meeting(self, meeting_id: str) -> None:
        """Remove a specific meeting by ID.
        
        Args:
            meeting_id: ID of the meeting to remove
            
        Raises:
            ValueError: If no meeting with the given ID exists
        """
        initial_count = len(self.meetings)
        self.meetings = [m for m in self.meetings if m.id != meeting_id]
        
        if len(self.meetings) == initial_count:
            raise ValueError(f"Meeting not found: {meeting_id}")
        
        self._save_to_storage()
    
    def _load_from_storage(self) -> None:
        """Load meetings from the storage file."""
        try:
            with open(self.storage_path, 'r') as f:
                data = json.load(f)
            
            self.meetings = []
            for meeting_data in data.get('meetings', []):
                # Parse the start_time string to datetime
                start_time_str = meeting_data.get('start_time')
                start_time = datetime.fromisoformat(start_time_str)
                
                meeting = Meeting(
                    id=meeting_data.get('id'),
                    title=meeting_data.get('title'),
                    start_time=start_time,
                    zoom_url=meeting_data.get('zoom_url'),
                    password=meeting_data.get('password'),
                    completed=meeting_data.get('completed', False),
                    permanent=meeting_data.get('permanent', False),
                    display_name=meeting_data.get('display_name'),
                    requires_auth=meeting_data.get('requires_auth', False)
                )
                self.meetings.append(meeting)
        
        except (json.JSONDecodeError, KeyError, ValueError) as e:
            # If there's an error loading, start with empty schedule
            self.meetings = []
    
    def _save_to_storage(self) -> None:
        """Save meetings to the storage file."""
        data = {
            'meetings': [
                {
                    'id': m.id,
                    'title': m.title,
                    'start_time': m.start_time.isoformat(),
                    'zoom_url': m.zoom_url,
                    'password': m.password,
                    'completed': m.completed,
                    'permanent': m.permanent,
                    'display_name': m.display_name,
                    'requires_auth': m.requires_auth
                }
                for m in self.meetings
            ]
        }
        
        with open(self.storage_path, 'w') as f:
            json.dump(data, f, indent=2)
