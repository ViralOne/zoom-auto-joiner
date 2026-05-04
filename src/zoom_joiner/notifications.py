"""Cross-platform desktop notifications."""

import logging
import platform
import subprocess
import shlex

logger = logging.getLogger("zoom_joiner")


def _sanitize(text: str) -> str:
    """Strip characters that could break shell/AppleScript/PowerShell strings."""
    return text.replace('"', '').replace("'", '').replace('\\', '').replace('\n', ' ')


def notify(title: str, message: str) -> None:
    """Send a desktop notification. Fails silently on unsupported platforms."""
    title = _sanitize(title)
    message = _sanitize(message)
    try:
        system = platform.system()
        if system == "Darwin":
            subprocess.Popen([
                "osascript", "-e",
                f'display notification "{message}" with title "{title}"',
            ])
        elif system == "Linux":
            subprocess.Popen(["notify-send", title, message])
        # Windows toast notifications are complex and fragile; skip for now
    except Exception as e:
        logger.debug(f"Desktop notification failed: {e}")
