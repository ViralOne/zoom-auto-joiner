"""Process monitoring for detecting meeting end events."""

import threading
import time
from datetime import datetime
from typing import Dict, Callable, Optional

import psutil

from .models import ActiveMeeting
from .logger import get_logger


class ProcessMonitor:
    """Monitors Zoom processes and browser sessions for meeting end detection.
    
    Runs a background thread that periodically checks if monitored meetings
    are still active. When a meeting ends, invokes a callback function.
    """
    
    def __init__(self, on_meeting_end: Optional[Callable[[ActiveMeeting, str], None]] = None):
        """Initialize the ProcessMonitor.
        
        Args:
            on_meeting_end: Callback function to invoke when a meeting ends.
                           Receives (ActiveMeeting, end_reason) as arguments.
        """
        self.active_meetings: Dict[str, ActiveMeeting] = {}
        self._monitoring_thread: Optional[threading.Thread] = None
        self._running = False
        self._stop_event = threading.Event()
        self._on_meeting_end = on_meeting_end
        self.logger = get_logger()
    
    def start_monitoring(self) -> None:
        """Start the background monitoring thread.
        
        If monitoring is already running, this method does nothing.
        The monitor checks meeting status every 5 seconds.
        """
        if self._running:
            self.logger.warning("ProcessMonitor is already running")
            return
        
        self._running = True
        self._stop_event.clear()
        
        # Start monitoring in a background thread
        self._monitoring_thread = threading.Thread(
            target=self._monitor_loop,
            daemon=True,
            name="ProcessMonitor"
        )
        self._monitoring_thread.start()
        
        self.logger.info("ProcessMonitor started")
    
    def stop_monitoring(self) -> None:
        """Stop the monitoring thread gracefully.
        
        Signals the monitoring thread to stop and waits for it to complete.
        If monitoring is not running, this method does nothing.
        """
        if not self._running:
            self.logger.warning("ProcessMonitor is not running")
            return
        
        self._running = False
        self._stop_event.set()
        
        # Wait for the thread to finish
        if self._monitoring_thread and self._monitoring_thread.is_alive():
            self._monitoring_thread.join(timeout=10)
        
        self.logger.info("ProcessMonitor stopped")
    
    def register_meeting(self, active_meeting: ActiveMeeting) -> None:
        """Register a new active meeting to monitor.
        
        Args:
            active_meeting: The active meeting to start monitoring
        """
        self.active_meetings[active_meeting.meeting_id] = active_meeting
        self.logger.info(
            f"Registered meeting '{active_meeting.title}' for monitoring "
            f"(method: {active_meeting.join_method})"
        )
    
    def check_meeting_status(self, meeting_id: str) -> bool:
        """Check if a meeting is still active.
        
        Args:
            meeting_id: The ID of the meeting to check
            
        Returns:
            True if the meeting is still active, False otherwise
        """
        if meeting_id not in self.active_meetings:
            return False
        
        meeting = self.active_meetings[meeting_id]
        
        if meeting.join_method == 'native':
            return self._check_native_process(meeting.process_id)
        elif meeting.join_method == 'browser':
            return self._check_browser_session(meeting.browser_driver)
        else:
            return False
    
    def _monitor_loop(self) -> None:
        """Background loop that checks meeting status every 5 seconds.
        
        For each active meeting, checks if it's still running. If a meeting
        has ended, invokes the callback and removes it from tracking.
        """
        while self._running and not self._stop_event.is_set():
            try:
                # Get a snapshot of current meetings to avoid modification during iteration
                meetings_to_check = list(self.active_meetings.items())
                
                for meeting_id, meeting in meetings_to_check:
                    # Check if meeting is still active
                    is_active = False
                    end_reason = "unknown"
                    
                    try:
                        if meeting.join_method == 'native':
                            is_active = self._check_native_process(meeting.process_id)
                            end_reason = "normal" if not is_active else None
                        elif meeting.join_method == 'browser':
                            is_active = self._check_browser_session(meeting.browser_driver)
                            end_reason = "normal" if not is_active else None
                    except Exception as e:
                        self.logger.error(
                            f"Error checking meeting '{meeting.title}': {e}"
                        )
                        is_active = False
                        end_reason = "crash"
                    
                    # If meeting has ended, invoke callback and remove from tracking
                    if not is_active:
                        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        self.logger.info(
                            f"[{timestamp}] Detected meeting end: '{meeting.title}' (reason: {end_reason})"
                        )
                        
                        # Remove from active meetings
                        if meeting_id in self.active_meetings:
                            del self.active_meetings[meeting_id]
                            self.logger.debug(f"[{timestamp}] Removed meeting from active tracking")
                        
                        # Invoke callback if provided
                        if self._on_meeting_end:
                            try:
                                self.logger.debug(f"[{timestamp}] Invoking meeting end callback...")
                                self._on_meeting_end(meeting, end_reason)
                                self.logger.debug(f"[{timestamp}] Meeting end callback completed")
                            except Exception as e:
                                self.logger.error(
                                    f"[{timestamp}] Error in meeting end callback: {e}"
                                )
                                import traceback
                                self.logger.error(traceback.format_exc())
            
            except Exception as e:
                timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                self.logger.error(f"[{timestamp}] Error in ProcessMonitor loop: {e}")
                import traceback
                self.logger.error(traceback.format_exc())
            
            # Wait 5 seconds before next check (or until stop signal)
            self._stop_event.wait(timeout=5)
    
    def _check_native_process(self, process_id: Optional[int]) -> bool:
        """Check if a native Zoom process is still running.
        
        Args:
            process_id: The process ID to check
            
        Returns:
            True if the process is still running, False otherwise
        """
        if process_id is None:
            return False
        
        try:
            return psutil.pid_exists(process_id)
        except Exception as e:
            self.logger.warning(f"Error checking process {process_id}: {e}")
            return False
    
    def _check_browser_session(self, driver) -> bool:
        """Check if a browser session is still active.
        
        Checks both if the session is alive and if the meeting has ended.
        Detects scenarios like:
        - Browser window closed by user
        - Meeting ended by host (shows modal with "This meeting has been ended by host")
        - User left the meeting
        
        Args:
            driver: The Selenium WebDriver instance
            
        Returns:
            True if the session is still active, False otherwise
        """
        if driver is None:
            return False
        
        try:
            # Try to get current URL - will fail if session closed
            _ = driver.current_url
            
            # Check if meeting has ended by looking for Zoom's end modal
            # The modal has class "zm-modal-body-title" with the end message
            try:
                from selenium.webdriver.common.by import By
                
                # Look for the modal title that appears when meeting ends
                modal_titles = driver.find_elements(By.CLASS_NAME, "zm-modal-body-title")
                
                for title in modal_titles:
                    title_text = title.text.lower()
                    
                    # Check for various end messages
                    end_indicators = [
                        "meeting has been ended",
                        "ended by host",
                        "you have left the meeting",
                        "meeting ended",
                        "this meeting is for authorized attendees only"
                    ]
                    
                    for indicator in end_indicators:
                        if indicator in title_text:
                            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                            self.logger.info(f"[{timestamp}] Detected meeting end modal: '{title.text}'")
                            return False
                
            except Exception as e:
                # If we can't check for modals, assume meeting is still active
                self.logger.debug(f"Could not check for end modals: {e}")
            
            return True
            
        except Exception:
            # Session is no longer active (browser closed)
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            self.logger.info(f"[{timestamp}] Browser session is no longer active (window closed)")
            return False
