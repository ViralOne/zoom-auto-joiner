"""Schedule parsing utilities for various calendar formats."""

import csv
import json
import re
from datetime import datetime
from typing import List
from urllib.parse import parse_qs, urlparse

from .models import Meeting


def parse_json_schedule(file_path: str) -> List[Meeting]:
    """Parse a JSON schedule file and return a list of Meeting objects.
    
    Expected JSON format:
    {
        "meetings": [
            {
                "id": "meeting-1",
                "title": "Team Standup",
                "start_time": "2026-01-20T09:00:00",
                "zoom_url": "https://zoom.us/j/123456789?pwd=abc123",
                "password": "abc123",
                "completed": false
            }
        ]
    }
    
    Args:
        file_path: Path to the JSON schedule file
        
    Returns:
        List of Meeting objects parsed from the file
        
    Raises:
        FileNotFoundError: If the file doesn't exist
        json.JSONDecodeError: If the file contains invalid JSON
        ValueError: If required fields are missing
    """
    import uuid
    
    with open(file_path, 'r') as f:
        data = json.load(f)
    
    meetings = []
    meeting_list = data.get('meetings', [])
    
    for meeting_data in meeting_list:
        # Parse the start_time string to datetime
        start_time_str = meeting_data.get('start_time')
        if isinstance(start_time_str, str):
            start_time = datetime.fromisoformat(start_time_str)
        else:
            start_time = start_time_str
        
        # Extract password from URL if not provided separately
        password = meeting_data.get('password')
        zoom_url = meeting_data.get('zoom_url', '')
        if not password and zoom_url:
            password = _extract_password_from_url(zoom_url)
        
        # Generate ID if not provided
        meeting_id = meeting_data.get('id', '') or f"meeting-{uuid.uuid4().hex[:8]}"
        
        meeting = Meeting(
            id=meeting_id,
            title=meeting_data.get('title', ''),
            start_time=start_time,
            zoom_url=zoom_url,
            password=password,
            completed=meeting_data.get('completed', False)
        )
        meetings.append(meeting)
    
    return meetings


def parse_csv_schedule(file_path: str) -> List[Meeting]:
    """Parse a CSV schedule file and return a list of Meeting objects.
    
    Expected CSV format (with header):
    id,title,start_time,zoom_url,password,completed
    meeting-1,Team Standup,2026-01-20T09:00:00,https://zoom.us/j/123456789,abc123,false
    
    Args:
        file_path: Path to the CSV schedule file
        
    Returns:
        List of Meeting objects parsed from the file
        
    Raises:
        FileNotFoundError: If the file doesn't exist
        ValueError: If required fields are missing
    """
    meetings = []
    
    with open(file_path, 'r', newline='') as f:
        reader = csv.DictReader(f)
        
        for row in reader:
            # Parse the start_time string to datetime
            start_time_str = row.get('start_time', '')
            start_time = datetime.fromisoformat(start_time_str)
            
            # Extract password from URL if not provided separately
            password = row.get('password', '') or None
            zoom_url = row.get('zoom_url', '')
            if not password and zoom_url:
                password = _extract_password_from_url(zoom_url)
            
            # Parse completed field
            completed_str = row.get('completed', 'false').lower()
            completed = completed_str in ('true', '1', 'yes')
            
            # Generate ID if not provided
            meeting_id = row.get('id', '') or f"meeting-{len(meetings) + 1}"
            
            meeting = Meeting(
                id=meeting_id,
                title=row.get('title', ''),
                start_time=start_time,
                zoom_url=zoom_url,
                password=password,
                completed=completed
            )
            meetings.append(meeting)
    
    return meetings


def parse_ics_schedule(file_path: str) -> List[Meeting]:
    """Parse an ICS calendar file and return a list of Meeting objects.
    
    Extracts Zoom meeting information from calendar events. Only events
    containing Zoom URLs will be included in the results.
    
    Args:
        file_path: Path to the ICS calendar file
        
    Returns:
        List of Meeting objects parsed from Zoom events in the calendar
        
    Raises:
        FileNotFoundError: If the file doesn't exist
    """
    meetings = []
    
    with open(file_path, 'r') as f:
        content = f.read()
    
    # Split into individual events
    events = _split_ics_events(content)
    
    for event in events:
        # Extract event properties
        summary = _extract_ics_field(event, 'SUMMARY')
        dtstart = _extract_ics_field(event, 'DTSTART')
        description = _extract_ics_field(event, 'DESCRIPTION')
        location = _extract_ics_field(event, 'LOCATION')
        uid = _extract_ics_field(event, 'UID')
        
        # Look for Zoom URL in description or location
        zoom_url = _extract_zoom_url(description) or _extract_zoom_url(location)
        
        if not zoom_url:
            # Skip events without Zoom URLs
            continue
        
        # Parse the start time
        start_time = _parse_ics_datetime(dtstart)
        if not start_time:
            continue
        
        # Extract password from URL
        password = _extract_password_from_url(zoom_url)
        
        # Generate meeting ID from UID or create one
        meeting_id = uid or f"ics-meeting-{len(meetings) + 1}"
        
        meeting = Meeting(
            id=meeting_id,
            title=summary or "Zoom Meeting",
            start_time=start_time,
            zoom_url=zoom_url,
            password=password,
            completed=False
        )
        meetings.append(meeting)
    
    return meetings


def _extract_password_from_url(url: str) -> str | None:
    """Extract the password parameter from a Zoom URL.
    
    Args:
        url: Zoom meeting URL
        
    Returns:
        Password string if found, None otherwise
    """
    if not url:
        return None
    
    try:
        parsed = urlparse(url)
        query_params = parse_qs(parsed.query)
        
        # Check for 'pwd' parameter
        if 'pwd' in query_params:
            return query_params['pwd'][0]
        
        # Check for 'password' parameter
        if 'password' in query_params:
            return query_params['password'][0]
        
    except Exception:
        pass
    
    return None


def _extract_zoom_url(text: str) -> str | None:
    """Extract a Zoom URL from text content.
    
    Args:
        text: Text that may contain a Zoom URL
        
    Returns:
        Zoom URL if found, None otherwise
    """
    if not text:
        return None
    
    # Pattern to match Zoom URLs
    zoom_pattern = r'https?://[^\s]*zoom\.us/[^\s]*'
    match = re.search(zoom_pattern, text, re.IGNORECASE)
    
    if match:
        return match.group(0)
    
    return None


def _split_ics_events(content: str) -> List[str]:
    """Split ICS content into individual event strings.
    
    Args:
        content: Full ICS file content
        
    Returns:
        List of event strings
    """
    events = []
    current_event = []
    in_event = False
    
    for line in content.split('\n'):
        line = line.strip()
        
        if line == 'BEGIN:VEVENT':
            in_event = True
            current_event = [line]
        elif line == 'END:VEVENT':
            current_event.append(line)
            events.append('\n'.join(current_event))
            current_event = []
            in_event = False
        elif in_event:
            current_event.append(line)
    
    return events


def _extract_ics_field(event: str, field_name: str) -> str:
    """Extract a field value from an ICS event.
    
    Args:
        event: ICS event string
        field_name: Name of the field to extract (e.g., 'SUMMARY', 'DTSTART')
        
    Returns:
        Field value if found, empty string otherwise
    """
    for line in event.split('\n'):
        if line.startswith(f'{field_name}:') or line.startswith(f'{field_name};'):
            # Extract value after the colon
            parts = line.split(':', 1)
            if len(parts) == 2:
                return parts[1].strip()
    
    return ''


def _parse_ics_datetime(dtstart: str) -> datetime | None:
    """Parse an ICS datetime string to a datetime object.
    
    Supports formats:
    - 20260120T090000 (basic format)
    - 20260120T090000Z (UTC)
    - 2026-01-20T09:00:00 (extended format)
    
    Args:
        dtstart: ICS datetime string
        
    Returns:
        datetime object if parsing succeeds, None otherwise
    """
    if not dtstart:
        return None
    
    # Remove timezone suffix for simplicity
    dtstart = dtstart.replace('Z', '').replace('T', '')
    
    try:
        # Try basic format: YYYYMMDDHHMMSS
        if len(dtstart) >= 14 and dtstart.isdigit():
            year = int(dtstart[0:4])
            month = int(dtstart[4:6])
            day = int(dtstart[6:8])
            hour = int(dtstart[8:10])
            minute = int(dtstart[10:12])
            second = int(dtstart[12:14])
            return datetime(year, month, day, hour, minute, second)
    except (ValueError, IndexError):
        pass
    
    try:
        # Try ISO format
        return datetime.fromisoformat(dtstart)
    except (ValueError, AttributeError):
        pass
    
    return None
