"""Process monitoring for detecting meeting end events."""

import threading
import time
from datetime import datetime
from typing import Dict, Callable, Optional

import psutil

from .models import ActiveMeeting
from .logger import get_logger


class ProcessMonitor:
    """Monitors Zoom processes and browser sessions for meeting end detection."""

    def __init__(self, on_meeting_end: Optional[Callable[[ActiveMeeting, str], None]] = None):
        self.active_meetings: Dict[str, ActiveMeeting] = {}
        self._lock = threading.Lock()
        self._monitoring_thread: Optional[threading.Thread] = None
        self._running = False
        self._stop_event = threading.Event()
        self._on_meeting_end = on_meeting_end
        self.logger = get_logger()

    def start_monitoring(self) -> None:
        if self._running:
            return
        self._running = True
        self._stop_event.clear()
        self._monitoring_thread = threading.Thread(target=self._monitor_loop, daemon=True, name="ProcessMonitor")
        self._monitoring_thread.start()
        self.logger.info("ProcessMonitor started")

    def stop_monitoring(self) -> None:
        if not self._running:
            return
        self._running = False
        self._stop_event.set()
        if self._monitoring_thread and self._monitoring_thread.is_alive():
            self._monitoring_thread.join(timeout=10)
        self.logger.info("ProcessMonitor stopped")

    def register_meeting(self, active_meeting: ActiveMeeting) -> None:
        with self._lock:
            self.active_meetings[active_meeting.meeting_id] = active_meeting
        self.logger.info(f"Registered meeting '{active_meeting.title}' for monitoring ({active_meeting.join_method})")

    def get_active_snapshot(self) -> dict[str, ActiveMeeting]:
        """Return a thread-safe copy of active meetings."""
        with self._lock:
            return dict(self.active_meetings)

    def check_meeting_status(self, meeting_id: str) -> bool:
        with self._lock:
            meeting = self.active_meetings.get(meeting_id)
        if not meeting:
            return False
        if meeting.join_method == 'native':
            return self._check_native_process(meeting.process_id)
        elif meeting.join_method == 'browser':
            return self._check_browser_session(meeting.browser_driver)
        return False

    def _monitor_loop(self) -> None:
        while self._running and not self._stop_event.is_set():
            try:
                with self._lock:
                    snapshot = list(self.active_meetings.items())

                for meeting_id, meeting in snapshot:
                    is_active = False
                    end_reason = "unknown"

                    try:
                        if meeting.join_method == 'native':
                            is_active = self._check_native_process(meeting.process_id)
                        elif meeting.join_method == 'browser':
                            is_active = self._check_browser_session(meeting.browser_driver)
                        if not is_active:
                            end_reason = "normal"
                    except Exception as e:
                        self.logger.error(f"Error checking meeting '{meeting.title}': {e}")
                        end_reason = "crash"

                    if not is_active:
                        self.logger.info(f"Detected meeting end: '{meeting.title}' (reason: {end_reason})")
                        with self._lock:
                            self.active_meetings.pop(meeting_id, None)
                        if self._on_meeting_end:
                            try:
                                self._on_meeting_end(meeting, end_reason)
                            except Exception as e:
                                self.logger.error(f"Error in meeting end callback: {e}")

            except Exception as e:
                self.logger.error(f"Error in ProcessMonitor loop: {e}")

            self._stop_event.wait(timeout=5)

    def _check_native_process(self, process_id: Optional[int]) -> bool:
        if process_id is None:
            return False
        try:
            return psutil.pid_exists(process_id)
        except Exception:
            return False

    def _check_browser_session(self, driver) -> bool:
        if driver is None:
            return False
        try:
            _ = driver.current_url
            try:
                from selenium.webdriver.common.by import By
                for title in driver.find_elements(By.CLASS_NAME, "zm-modal-body-title"):
                    text = title.text.lower()
                    if any(ind in text for ind in [
                        "meeting has been ended", "ended by host",
                        "you have left the meeting", "meeting ended",
                        "this meeting is for authorized attendees only",
                    ]):
                        self.logger.info(f"Detected meeting end modal: '{title.text}'")
                        return False
            except Exception:
                pass
            return True
        except Exception:
            return False
