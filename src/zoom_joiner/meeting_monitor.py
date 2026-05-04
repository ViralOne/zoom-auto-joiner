"""Meeting monitoring service for automatic Zoom meeting joining."""

import logging
import signal
import threading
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
from .notifications import notify

MAX_JOIN_RETRIES = 3


class MeetingMonitor:
    """Monitors scheduled meetings and automatically joins them."""

    def __init__(self, store: MeetingStore, joiner: MeetingJoiner, config: ConfigManager):
        self.store = store
        self.joiner = joiner
        self.config = config
        self.logger = get_logger()

        self.process_monitor = ProcessMonitor(on_meeting_end=self._on_meeting_end)

        history_file = Path.home() / ".zoom-joiner" / "meeting_history.json"
        self.meeting_history = MeetingHistory(history_file)

        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._signal_handlers_installed = False
        # Track retry counts per meeting id
        self._retry_counts: dict[str, int] = {}

    def start(self) -> None:
        if self._running:
            self.logger.warning("Monitor is already running")
            return

        self._running = True
        self._stop_event.clear()
        self._install_signal_handlers()
        self.process_monitor.start_monitoring()

        self._thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self._thread.start()
        self.logger.info("Monitor started")

    def stop(self) -> None:
        if not self._running:
            self.logger.warning("Monitor is not running")
            return

        self._running = False
        self._stop_event.set()
        self.process_monitor.stop_monitoring()

        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=5)
        self.logger.info("Monitor stopped")

    def is_running(self) -> bool:
        return self._running

    def _monitor_loop(self) -> None:
        while self._running and not self._stop_event.is_set():
            try:
                advance_minutes = self.config.get_advance_join_minutes()
                upcoming_meetings = self.store.get_upcoming_meetings(advance_minutes)

                if upcoming_meetings:
                    self.logger.info(f"Found {len(upcoming_meetings)} meeting(s) ready to join")

                for meeting in upcoming_meetings:
                    self._join_with_retry(meeting)

            except Exception as e:
                self.logger.error(f"Error in monitoring loop: {e}")

            self._stop_event.wait(timeout=30)

    def _join_with_retry(self, meeting) -> None:
        """Attempt to join a meeting with retries on failure."""
        retries = self._retry_counts.get(meeting.id, 0)

        self.logger.info(f"Joining meeting: {meeting.title}")
        try:
            result = self.joiner.join_meeting(meeting)

            if result.success:
                self.logger.info(f"Successfully joined '{meeting.title}' via {result.method}")
                notify(f"Joined: {meeting.title}", f"Connected via {result.method}")
                self._retry_counts.pop(meeting.id, None)

                active_meeting = ActiveMeeting(
                    meeting_id=meeting.id,
                    title=meeting.title,
                    join_time=datetime.now().astimezone(),
                    join_method=result.method,
                    process_id=result.process_id,
                    browser_driver=result.browser_driver,
                    permanent=meeting.permanent,
                )
                self.process_monitor.register_meeting(active_meeting)
                self.store.mark_completed(meeting.id)
            else:
                retries += 1
                self._retry_counts[meeting.id] = retries
                self.logger.error(
                    f"Failed to join '{meeting.title}' (attempt {retries}/{MAX_JOIN_RETRIES}): "
                    f"{result.error_message}"
                )
                if retries >= MAX_JOIN_RETRIES:
                    self.logger.error(f"Giving up on '{meeting.title}' after {MAX_JOIN_RETRIES} attempts")
                    notify(f"Failed: {meeting.title}", "Max retries exceeded")
                    self._retry_counts.pop(meeting.id, None)
                    self.store.mark_completed(meeting.id)
                # else: will be retried on next loop iteration

        except Exception as e:
            self.logger.error(f"Error joining '{meeting.title}': {e}")
            retries += 1
            self._retry_counts[meeting.id] = retries
            if retries >= MAX_JOIN_RETRIES:
                self._retry_counts.pop(meeting.id, None)
                try:
                    self.store.mark_completed(meeting.id)
                except Exception as mark_error:
                    self.logger.error(f"Failed to mark meeting as completed: {mark_error}")

    def _install_signal_handlers(self) -> None:
        if self._signal_handlers_installed:
            return

        def signal_handler(signum, frame):
            name = "SIGINT" if signum == signal.SIGINT else "SIGTERM"
            self.logger.info(f"Received {name}, initiating graceful shutdown...")
            self._graceful_shutdown()

        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
        self._signal_handlers_installed = True

    def _graceful_shutdown(self) -> None:
        try:
            if self._running:
                self.logger.info("Stopping monitor...")
                self.stop()

            self.logger.info("Saving current state...")
            self.store.save()

            self.logger.info("Flushing logs...")
            for handler in self.logger.handlers:
                handler.flush()
            for handler in logging.root.handlers:
                handler.flush()

            self.logger.info("Graceful shutdown complete")
        except Exception as e:
            self.logger.error(f"Error during graceful shutdown: {e}")
        finally:
            for handler in self.logger.handlers:
                handler.flush()

    def _on_meeting_end(self, active_meeting: ActiveMeeting, end_reason: str) -> None:
        """Callback invoked when a meeting ends."""
        try:
            end_time = datetime.now().astimezone()
            duration = (end_time - active_meeting.join_time).total_seconds() / 60.0

            self.logger.info(f"Meeting '{active_meeting.title}' ended (reason: {end_reason}, duration: {duration:.1f}m)")
            notify(f"Ended: {active_meeting.title}", f"Duration: {duration:.0f} minutes")

            history_entry = MeetingHistoryEntry(
                meeting_id=active_meeting.meeting_id,
                title=active_meeting.title,
                join_time=active_meeting.join_time,
                end_time=end_time,
                duration_minutes=duration,
                join_method=active_meeting.join_method,
                end_reason=end_reason,
            )
            self.meeting_history.add_entry(history_entry)

            if active_meeting.permanent:
                self._reset_permanent_meeting(active_meeting.meeting_id)

            if active_meeting.join_method == 'browser' and active_meeting.browser_driver:
                self._cleanup_browser(active_meeting.browser_driver)

        except Exception as e:
            self.logger.error(f"Error handling meeting end: {e}")
            import traceback
            self.logger.error(traceback.format_exc())

    def _reset_permanent_meeting(self, meeting_id: str) -> None:
        """Reset a permanent meeting to the next future occurrence at the same time-of-day."""
        try:
            all_meetings = self.store.get_all_meetings()
            meeting = next((m for m in all_meetings if m.id == meeting_id), None)
            if not meeting:
                self.logger.warning(f"Meeting {meeting_id} not found for reset")
                return

            now = datetime.now().astimezone()
            original_time = meeting.start_time
            # Advance day-by-day until the next occurrence is in the future
            next_time = original_time + timedelta(days=1)
            while next_time <= now:
                next_time += timedelta(days=1)

            meeting.start_time = next_time
            meeting.completed = False
            self.store.save()

            self.logger.info(f"Reset permanent meeting '{meeting.title}' to {next_time.strftime('%Y-%m-%d %H:%M')}")
        except Exception as e:
            self.logger.error(f"Error resetting permanent meeting: {e}")

    def _cleanup_browser(self, driver) -> None:
        try:
            if driver:
                driver.quit()
                self.logger.info("Browser driver quit successfully")
        except Exception as e:
            self.logger.warning(f"Error cleaning up browser: {e}")
            try:
                if driver:
                    driver.close()
            except Exception:
                pass
