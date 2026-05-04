"""Schedule parsing utilities for various calendar formats."""

import csv
import json
import re
from datetime import datetime, timezone
from typing import List
from urllib.parse import parse_qs, urlparse

from .models import Meeting


def parse_json_schedule(file_path: str) -> List[Meeting]:
    """Parse a JSON schedule file."""
    import uuid

    with open(file_path, 'r') as f:
        data = json.load(f)

    meetings = []
    for md in data.get('meetings', []):
        start_time_str = md.get('start_time')
        start_time = datetime.fromisoformat(start_time_str) if isinstance(start_time_str, str) else start_time_str

        password = md.get('password')
        zoom_url = md.get('zoom_url', '')
        if not password and zoom_url:
            password = _extract_password_from_url(zoom_url)

        meeting_id = md.get('id', '') or f"meeting-{uuid.uuid4().hex[:8]}"

        meetings.append(Meeting(
            id=meeting_id,
            title=md.get('title', ''),
            start_time=start_time,
            zoom_url=zoom_url,
            password=password,
            completed=md.get('completed', False),
        ))
    return meetings


def parse_csv_schedule(file_path: str) -> List[Meeting]:
    """Parse a CSV schedule file."""
    meetings = []
    with open(file_path, 'r', newline='') as f:
        for row in csv.DictReader(f):
            start_time = datetime.fromisoformat(row.get('start_time', ''))
            password = row.get('password', '') or None
            zoom_url = row.get('zoom_url', '')
            if not password and zoom_url:
                password = _extract_password_from_url(zoom_url)

            completed_str = row.get('completed', 'false').lower()
            meeting_id = row.get('id', '') or f"meeting-{len(meetings) + 1}"

            meetings.append(Meeting(
                id=meeting_id,
                title=row.get('title', ''),
                start_time=start_time,
                zoom_url=zoom_url,
                password=password,
                completed=completed_str in ('true', '1', 'yes'),
            ))
    return meetings


def parse_ics_schedule(file_path: str) -> List[Meeting]:
    """Parse an ICS calendar file, extracting events with Zoom URLs."""
    meetings = []
    with open(file_path, 'r') as f:
        content = f.read()

    for event in _split_ics_events(content):
        summary = _extract_ics_field(event, 'SUMMARY')
        dtstart_raw = _extract_ics_dtstart(event)
        description = _extract_ics_field(event, 'DESCRIPTION')
        location = _extract_ics_field(event, 'LOCATION')
        uid = _extract_ics_field(event, 'UID')

        zoom_url = _extract_zoom_url(description) or _extract_zoom_url(location)
        if not zoom_url:
            continue

        start_time = _parse_ics_datetime(dtstart_raw)
        if not start_time:
            continue

        meetings.append(Meeting(
            id=uid or f"ics-meeting-{len(meetings) + 1}",
            title=summary or "Zoom Meeting",
            start_time=start_time,
            zoom_url=zoom_url,
            password=_extract_password_from_url(zoom_url),
            completed=False,
        ))
    return meetings


# --- helpers ---

def _extract_password_from_url(url: str) -> str | None:
    if not url:
        return None
    try:
        params = parse_qs(urlparse(url).query)
        pwd_list = params.get('pwd') or params.get('password')
        return pwd_list[0] if pwd_list else None
    except Exception:
        return None


def _extract_zoom_url(text: str) -> str | None:
    if not text:
        return None
    match = re.search(r'https?://[^\s]*zoom\.us/[^\s]*', text, re.IGNORECASE)
    return match.group(0) if match else None


def _split_ics_events(content: str) -> List[str]:
    events = []
    current: list[str] = []
    in_event = False
    for line in content.split('\n'):
        stripped = line.strip()
        if stripped == 'BEGIN:VEVENT':
            in_event = True
            current = [stripped]
        elif stripped == 'END:VEVENT':
            current.append(stripped)
            events.append('\n'.join(current))
            current = []
            in_event = False
        elif in_event:
            current.append(stripped)
    return events


def _extract_ics_field(event: str, field_name: str) -> str:
    """Extract a simple field value from an ICS event."""
    for line in event.split('\n'):
        if line.startswith(f'{field_name}:') or line.startswith(f'{field_name};'):
            parts = line.split(':', 1)
            if len(parts) == 2:
                return parts[1].strip()
    return ''


def _extract_ics_dtstart(event: str) -> str:
    """Extract the raw DTSTART line (including params like TZID) from an ICS event."""
    for line in event.split('\n'):
        if line.startswith('DTSTART'):
            return line.strip()
    return ''


def _parse_ics_datetime(dtstart_line: str) -> datetime | None:
    """Parse an ICS DTSTART line to a timezone-aware datetime.

    Handles:
      DTSTART:20260120T090000Z          -> UTC
      DTSTART:20260120T090000           -> local tz
      DTSTART;TZID=America/New_York:20260120T090000
      DTSTART;VALUE=DATE:20260120
    """
    if not dtstart_line:
        return None

    # Split params from value at the last ':'
    # e.g. "DTSTART;TZID=America/New_York:20260120T090000"
    colon_idx = dtstart_line.rfind(':')
    if colon_idx == -1:
        return None
    value = dtstart_line[colon_idx + 1:].strip()
    params_part = dtstart_line[:colon_idx]

    if not value:
        return None

    # Check for TZID parameter
    tzid = None
    if 'TZID=' in params_part:
        match = re.search(r'TZID=([^;:]+)', params_part)
        if match:
            tzid = match.group(1)

    is_utc = value.endswith('Z')
    value = value.rstrip('Z')

    # Try basic format: YYYYMMDDTHHMMSS
    try:
        if 'T' in value:
            dt = datetime.strptime(value, '%Y%m%dT%H%M%S')
        elif len(value) == 8 and value.isdigit():
            # DATE only: YYYYMMDD
            dt = datetime.strptime(value, '%Y%m%d')
        else:
            # Fallback to ISO
            dt = datetime.fromisoformat(value)
    except (ValueError, AttributeError):
        return None

    # Apply timezone
    if is_utc:
        dt = dt.replace(tzinfo=timezone.utc)
    elif tzid:
        try:
            from zoneinfo import ZoneInfo
            dt = dt.replace(tzinfo=ZoneInfo(tzid))
        except (ImportError, KeyError):
            # zoneinfo not available or unknown tz, treat as local
            dt = dt.astimezone()
    else:
        # Naive → local timezone
        dt = dt.astimezone()

    return dt
