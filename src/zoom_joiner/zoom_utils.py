"""Utilities for handling Zoom URLs and meeting information."""

import re
from urllib.parse import urlparse, parse_qs, quote


def extract_meeting_id(zoom_url: str) -> str | None:
    """Extract the meeting ID from a Zoom URL."""
    if not zoom_url:
        return None
    match = re.search(r'/j/(\d+)', zoom_url)
    if match:
        return match.group(1)
    match = re.search(r'confno=(\d+)', zoom_url)
    if match:
        return match.group(1)
    return None


def extract_password(zoom_url: str) -> str | None:
    """Extract the password from a Zoom URL query string."""
    if not zoom_url:
        return None
    try:
        params = parse_qs(urlparse(zoom_url).query)
        pwd_list = params.get('pwd')
        return pwd_list[0] if pwd_list else None
    except Exception:
        return None


def build_zoom_url_scheme(
    meeting_id: str,
    display_name: str,
    password: str | None = None,
) -> str:
    """Build a zoommtg:// URL for launching the native Zoom client."""
    url = f"zoommtg://zoom.us/join?confno={meeting_id}"
    url += f"&uname={quote(display_name)}"
    if password:
        url += f"&pwd={quote(password)}"
    return url
