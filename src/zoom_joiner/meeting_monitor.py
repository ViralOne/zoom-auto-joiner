"""Meeting monitoring service for automatic Zoom meeting joining."""

import logging
import signal
import threading
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

from .meeting_store import MeetingStore
from .meeting_joiner import MeetingJoiner
from .config_manager import ConfigManager
from .process_monitor import ProcessMonitor
from .meeting_history import MeetingHistory
from .models import ActiveMeeting, MeetingHistoryEntry
from .logger import get_logger


class MeetingMonitor:
    """Monitors scheduled meetings and automatically joins them at the appropriate time.
    
    Runs in a background thread, checking the schedule every 30 seconds for meetings
    that need to be joined. Uses the configured advance join time to determine when
    to trigger the join process.
    """
    
    def __init__(self, store: MeetingStore, joiner: MeetingJoiner, config: ConfigManager):
        """Initialize the MeetingMonitor.
        
        Args:
            store: MeetingStore instance for accessing scheduled meetings
            joiner: MeetingJoiner instance for joining meetings
            config: ConfigManager instance for accessing configuration
        """
        self.store = store
        self.joiner = joiner
        self.config = config
        self.logger = get_logger()
        
        # Initialize ProcessMonitor with callback
        self.process_monitor = ProcessMonitor(on_meeting_end=self._on_meeting_end)
        
        # Initialize MeetingHistory
        history_file = Path.home() / ".zoom-joiner" / "meeting_history.json"
        self.meeting_history = MeetingHistory(history_file)
        
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._signal_handlers_installed = False
    
    def start(self) -> None:
        """Start the monitoring service in a background thread.
        
        If the monitor is already running, this method does nothing.
        The monitor will check for upcoming meetings every 30 seconds.
        """
        if self._running:
            self.logger.warning("Monitor is already running")
            return
        
        self._running = True
        self._stop_event.clear()
        
        # Install signal handlers
        self._install_signal_handlers()
        
        # Start ProcessMonitor
        self.process_monitor.start_monitoring()
        
        # Start monitoring in a background thread
        self._thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self._thread.start()
        
        self.logger.info("Monitor started")
    
    def stop(self) -> None:
        """Stop the monitoring service gracefully.
        
        Signals the monitoring thread to stop and waits for it to complete.
        If the monitor is not running, this method does nothing.
        """
        if not self._running:
            self.logger.warning("Monitor is not running")
            return
        
        self._running = False
        self._stop_event.set()
        
        # Stop ProcessMonitor
        self.process_monitor.stop_monitoring()
        
        # Wait for the thread to finish
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=5)
        
        self.logger.info("Monitor stopped")
    
    def is_running(self) -> bool:
        """Check if the monitor is currently running.
        
        Returns:
            True if the monitor is running, False otherwise
        """
        return self._running
    
    def _monitor_loop(self) -> None:
        """Main monitoring loop that runs in the background thread.
        
        Checks for upcoming meetings every 30 seconds and joins them
        when they fall within the configured advance join window.
        """
        while self._running and not self._stop_event.is_set():
            try:
                # Get the advance join time from config
                advance_minutes = self.config.get_advance_join_minutes()
                
                # Get upcoming meetings within the join window
                upcoming_meetings = self.store.get_upcoming_meetings(advance_minutes)
                
                if upcoming_meetings:
                    self.logger.info(
                        f"Found {len(upcoming_meetings)} meeting(s) ready to join"
                    )
                
                # Join each upcoming meeting
                for meeting in upcoming_meetings:
                    self.logger.info(f"Joining meeting: {meeting.title}")
                    
                    try:
                        # Attempt to join the meeting
                        result = self.joiner.join_meeting(meeting)
                        
                        if result.success:
                            self.logger.info(
                                f"Successfully joined meeting '{meeting.title}' "
                                f"via {result.method}"
                            )
                            
                            # Register meeting with ProcessMonitor for end detection
                            active_meeting = ActiveMeeting(
                                meeting_id=meeting.id,
                                title=meeting.title,
                                join_time=datetime.now(),
                                join_method=result.method,
                                process_id=result.process_id,
                                browser_driver=result.browser_driver,
                                permanent=meeting.permanent
                            )
                            self.process_monitor.register_meeting(active_meeting)
                            
                        else:
                            self.logger.error(
                                f"Failed to join meeting '{meeting.title}': "
                                f"{result.error_message}"
                            )
                        
                        # Mark the meeting as completed regardless of success
                        # to prevent repeated join attempts
                        self.store.mark_completed(meeting.id)
                        self.logger.info(f"Marked meeting '{meeting.title}' as completed")
                        
                    except Exception as e:
                        # Log the error but continue monitoring
                        self.logger.error(
                            f"Error joining meeting '{meeting.title}': {str(e)}"
                        )
                        
                        # Still mark as completed to avoid repeated failures
                        try:
                            self.store.mark_completed(meeting.id)
                        except Exception as mark_error:
                            self.logger.error(
                                f"Failed to mark meeting as completed: {str(mark_error)}"
                            )
            
            except Exception as e:
                # Log any unexpected errors in the monitoring loop
                self.logger.error(f"Error in monitoring loop: {str(e)}")
            
            # Wait 30 seconds before next check (or until stop signal)
            self._stop_event.wait(timeout=30)
    
    def _install_signal_handlers(self) -> None:
        """Install signal handlers for graceful shutdown.
        
        Handles SIGINT (Ctrl+C) and SIGTERM (kill command) to ensure
        the monitor stops gracefully and saves state before exiting.
        """
        if self._signal_handlers_installed:
            return
        
        def signal_handler(signum, frame):
            """Handle shutdown signals."""
            signal_name = "SIGINT" if signum == signal.SIGINT else "SIGTERM"
            self.logger.info(f"Received {signal_name}, initiating graceful shutdown...")
            self._graceful_shutdown()
        
        # Install handlers for SIGINT and SIGTERM
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
        
        self._signal_handlers_installed = True
        self.logger.debug("Signal handlers installed")
    
    def _graceful_shutdown(self) -> None:
        """Perform graceful shutdown of the monitor.
        
        This method:
        1. Stops the monitoring loop
        2. Saves the current state to storage
        3. Flushes all log handlers
        4. Exits the process
        """
        try:
            # Stop the monitor
            if self._running:
                self.logger.info("Stopping monitor...")
                self.stop()
            
            # Save current state (meetings are already saved by MeetingStore)
            # The store automatically saves on each operation, but we ensure it's persisted
            self.logger.info("Saving current state...")
            self.store._save_to_storage()
            
            # Flush all log handlers to ensure logs are written
            self.logger.info("Flushing logs...")
            for handler in self.logger.handlers:
                handler.flush()
            
            # Also flush the root logger handlers
            for handler in logging.root.handlers:
                handler.flush()
            
            self.logger.info("Graceful shutdown complete")
            
        except Exception as e:
            # Log any errors during shutdown, but continue
            self.logger.error(f"Error during graceful shutdown: {str(e)}")
        
        finally:
            # Flush one more time to ensure the shutdown complete message is written
            for handler in self.logger.handlers:
                handler.flush()


    
    def _on_meeting_end(self, active_meeting: ActiveMeeting, end_reason: str) -> None:
        """Callback invoked when a meeting ends.
        
        Handles meeting end by:
        1. Logging meeting end with timestamp
        2. Calculating duration
        3. Adding entry to meeting history
        4. Resetting permanent meetings
        5. Cleaning up browser sessions
        
        Args:
            active_meeting: The meeting that ended
            end_reason: Reason for meeting end ('normal', 'crash', 'timeout', 'unknown')
        """
        try:
            end_time = datetime.now()
            timestamp = end_time.strftime("%Y-%m-%d %H:%M:%S")
            
            # Log meeting end with timestamp
            self.logger.info(f"[{timestamp}] Meeting '{active_meeting.title}' has ended (reason: {end_reason})")
            
            duration = (end_time - active_meeting.join_time).total_seconds() / 60.0
            
            self.logger.info(
                f"[{timestamp}] Meeting duration: {duration:.1f} minutes "
                f"(joined at {active_meeting.join_time.strftime('%H:%M:%S')})"
            )
            
            # Create and add history entry
            history_entry = MeetingHistoryEntry(
                meeting_id=active_meeting.meeting_id,
                title=active_meeting.title,
                join_time=active_meeting.join_time,
                end_time=end_time,
                duration_minutes=duration,
                join_method=active_meeting.join_method,
                end_reason=end_reason
            )
            self.meeting_history.add_entry(history_entry)
            self.logger.info(f"[{timestamp}] Meeting added to history")
            
            # Handle permanent meeting reset
            if active_meeting.permanent:
                self._reset_permanent_meeting(active_meeting.meeting_id)
            
            # Clean up browser session if applicable
            if active_meeting.join_method == 'browser' and active_meeting.browser_driver:
                self.logger.info(f"[{timestamp}] Closing browser window...")
                self._cleanup_browser(active_meeting.browser_driver)
                self.logger.info(f"[{timestamp}] Browser window closed")
            
            self.logger.info(f"[{timestamp}] Meeting cleanup completed")
                
        except Exception as e:
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            self.logger.error(f"[{timestamp}] Error handling meeting end: {e}")
            import traceback
            self.logger.error(traceback.format_exc())
    
    def _reset_permanent_meeting(self, meeting_id: str) -> None:
        """Reset a permanent meeting for the next occurrence.
        
        Updates the meeting's start_time to tomorrow at the same time
        and resets the completed status.
        
        Args:
            meeting_id: ID of the permanent meeting to reset
        """
        try:
            # Get the meeting from store
            all_meetings = self.store.get_all_meetings()
            meeting = next((m for m in all_meetings if m.id == meeting_id), None)
            
            if not meeting:
                self.logger.warning(f"Meeting {meeting_id} not found for reset")
                return
            
            # Calculate next occurrence (tomorrow at same time)
            next_time = meeting.start_time + timedelta(days=1)
            meeting.start_time = next_time
            meeting.completed = False
            
            # Save the updated meeting
            self.store._save_to_storage()
            
            self.logger.info(
                f"Reset permanent meeting '{meeting.title}' to {next_time.strftime('%Y-%m-%d %H:%M')}"
            )
            
        except Exception as e:
            self.logger.error(f"Error resetting permanent meeting: {e}")
    
    def _cleanup_browser(self, driver) -> None:
        """Clean up a browser session.
        
        Attempts to close the browser driver gracefully.
        
        Args:
            driver: The Selenium WebDriver instance to close
        """
        try:
            if driver:
                timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                self.logger.debug(f"[{timestamp}] Attempting to quit browser driver...")
                
                # Try to quit gracefully
                driver.quit()
                
                self.logger.info(f"[{timestamp}] Browser driver quit successfully")
        except Exception as e:
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            self.logger.warning(f"[{timestamp}] Error cleaning up browser: {e}")
            
            # Try to force close if quit failed
            try:
                if driver:
                    driver.close()
                    self.logger.info(f"[{timestamp}] Browser force-closed")
            except:
                pass
