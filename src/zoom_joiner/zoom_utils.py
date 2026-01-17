"""Utilities for handling Zoom URLs and meeting information."""

import re
from urllib.parse import urlparse, parse_qs


def extract_meeting_id(zoom_url: str) -> str | None:
    """
    Extract the meeting ID from a Zoom URL.
    
    Supports various Zoom URL formats:
    - https://zoom.us/j/123456789
    - https://zoom.us/j/123456789?pwd=abc123
    - https://us05web.zoom.us/j/123456789
    - zoommtg://zoom.us/join?confno=123456789
    
    Args:
        zoom_url: The Zoom meeting URL
        
    Returns:
        The meeting ID as a string, or None if not found
    """
    if not zoom_url:
        return None
    
    # Try to extract from /j/ path format
    match = re.search(r'/j/(\d+)', zoom_url)
    if match:
        return match.group(1)
    
    # Try to extract from confno parameter (zoommtg:// scheme)
    match = re.search(r'confno=(\d+)', zoom_url)
    if match:
        return match.group(1)
    
    return None


def extract_password(zoom_url: str) -> str | None:
    """
    Extract the password from a Zoom URL.
    
    Looks for the 'pwd' parameter in the URL query string.
    
    Args:
        zoom_url: The Zoom meeting URL
        
    Returns:
        The password as a string, or None if not found
    """
    if not zoom_url:
        return None
    
    try:
        # Parse the URL and extract query parameters
        parsed = urlparse(zoom_url)
        query_params = parse_qs(parsed.query)
        
        # Get the 'pwd' parameter
        if 'pwd' in query_params:
            return query_params['pwd'][0]
    except Exception:
        pass
    
    return None


def build_zoom_url_scheme(
    meeting_id: str,
    display_name: str,
    password: str | None = None
) -> str:
    """
    Build a Zoom URL scheme for launching the native client.
    
    Creates a zoommtg:// URL that can be used to launch the Zoom
    desktop application directly with the meeting parameters.
    
    Args:
        meeting_id: The Zoom meeting ID
        display_name: The display name to use when joining
        password: Optional meeting password
        
    Returns:
        A zoommtg:// URL scheme string
    """
    # Start with base URL
    url = f"zoommtg://zoom.us/join?confno={meeting_id}"
    
    # Add display name (URL encode spaces and special chars)
    encoded_name = display_name.replace(" ", "%20")
    url += f"&uname={encoded_name}"
    
    # Add password if provided
    if password:
        url += f"&pwd={password}"
    
    return url
