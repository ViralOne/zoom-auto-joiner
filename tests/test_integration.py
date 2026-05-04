"""Integration tests for the join flow and meeting end callback chain.

Covers:
  #18 - Integration test for native join flow (URL scheme + subprocess)
  #19 - Meeting end callback chain (end → history → permanent reset → browser cleanup)
"""

import json
import tempfile
import time
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import Mock, MagicMock, patch

import pytest

from zoom_joiner.models import Meeting, Config, ActiveMeeting, MeetingHistoryEntry
from zoom_joiner.meeting_joiner import MeetingJoiner, JoinResult
from zoom_joiner.meeting_monitor import MeetingMonitor
from zoom_joiner.meeting_store import MeetingStore
from zoom_joiner.meeting_history import MeetingHistory
from zoom_joiner.config_manager import ConfigManager
from zoom_joiner.process_monitor import ProcessMonitor


class TestNativeJoinFlow:
    """Integration test: verify the native join path constructs the correct URL and calls subprocess."""

    @pytest.fixture
    def config(self):
        return Config(display_name="Test User", join_method="app")

    @pytest.fixture
    def meeting(self):
        return Meeting(
            id="join-test-1",
            title="Native Join Test",
            start_time=datetime.now(),
            zoom_url="https://zoom.us/j/123456789?pwd=secret",
        )

    @patch("psutil.process_iter", return_value=[])
    @patch("zoom_joiner.meeting_joiner.subprocess.Popen")
    @patch("zoom_joiner.meeting_joiner.platform.system", return_value="Darwin")
    def test_native_join_constructs_correct_url(self, mock_system, mock_popen, mock_psutil, config, meeting):
        """Verify the zoommtg:// URL is built correctly and Popen is called with ['open', url]."""
        creds = Mock()
        joiner = MeetingJoiner(config, creds)
        result = joiner.join_meeting(meeting)

        assert result.success is True
        assert result.method == "native"

        # Verify Popen was called with 'open' and a zoommtg:// URL
        mock_popen.assert_called_once()
        args = mock_popen.call_args[0][0]
        assert args[0] == "open"
        assert "zoommtg://zoom.us/join?confno=123456789" in args[1]
        assert "uname=Test%20User" in args[1]
        assert "pwd=secret" in args[1]

    @patch("psutil.process_iter", return_value=[])
    @patch("zoom_joiner.meeting_joiner.subprocess.Popen")
    @patch("zoom_joiner.meeting_joiner.platform.system", return_value="Linux")
    def test_native_join_linux_uses_xdg_open(self, mock_system, mock_popen, mock_psutil, config, meeting):
        creds = Mock()
        joiner = MeetingJoiner(config, creds)
        result = joiner.join_meeting(meeting)

        assert result.success is True
        args = mock_popen.call_args[0][0]
        assert args[0] == "xdg-open"

    def test_native_join_fails_with_bad_url(self, config):
        """Verify join fails gracefully with an invalid URL."""
        meeting = Meeting(
            id="bad-url",
            title="Bad URL",
            start_time=datetime.now(),
            zoom_url="https://example.com/not-a-zoom-url",
        )
        creds = Mock()
        joiner = MeetingJoiner(config, creds)
        result = joiner.join_meeting(meeting)
        assert result.success is False


class TestMeetingEndCallbackChain:
    """Integration test: verify the full meeting end → history → reset → cleanup chain."""

    @pytest.fixture
    def tmpdir(self):
        with tempfile.TemporaryDirectory() as d:
            yield Path(d)

    def test_meeting_end_records_history(self, tmpdir):
        """When a meeting ends, it should appear in meeting history."""
        schedule_path = tmpdir / "schedule.json"
        config_path = tmpdir / "config.json"
        history_path = tmpdir / "history.json"

        store = MeetingStore(storage_path=str(schedule_path))
        config_mgr = ConfigManager(config_path=config_path)
        config_mgr.save_config(Config(display_name="Test"))
        joiner = MeetingJoiner(config_mgr.load_config(), Mock())

        monitor = MeetingMonitor(store, joiner, config_mgr)
        monitor.meeting_history = MeetingHistory(history_path)

        join_time = datetime.now().astimezone() - timedelta(minutes=30)
        active = ActiveMeeting(
            meeting_id="hist-test",
            title="History Test",
            join_time=join_time,
            join_method="native",
            process_id=99999,
        )

        monitor._on_meeting_end(active, "normal")

        entries = monitor.meeting_history.get_recent(days=1)
        assert len(entries) == 1
        assert entries[0].meeting_id == "hist-test"
        assert entries[0].title == "History Test"
        assert entries[0].end_reason == "normal"
        assert entries[0].duration_minutes >= 29.0

    def test_permanent_meeting_reset_on_end(self, tmpdir):
        """When a permanent meeting ends, it should be reset to the next future occurrence."""
        schedule_path = tmpdir / "schedule.json"
        config_path = tmpdir / "config.json"
        history_path = tmpdir / "history.json"

        store = MeetingStore(storage_path=str(schedule_path))
        config_mgr = ConfigManager(config_path=config_path)
        config_mgr.save_config(Config(display_name="Test"))
        joiner = MeetingJoiner(config_mgr.load_config(), Mock())

        # Add a permanent meeting with a past start time
        yesterday = datetime.now().astimezone() - timedelta(days=1)
        meeting = Meeting(
            id="perm-reset",
            title="Daily Standup",
            start_time=yesterday,
            zoom_url="https://zoom.us/j/111",
            permanent=True,
        )
        store.add_meeting(meeting)

        monitor = MeetingMonitor(store, joiner, config_mgr)
        monitor.meeting_history = MeetingHistory(history_path)

        active = ActiveMeeting(
            meeting_id="perm-reset",
            title="Daily Standup",
            join_time=yesterday,
            join_method="native",
            permanent=True,
        )

        monitor._on_meeting_end(active, "normal")

        # Verify the meeting was reset to a future time
        updated = store.get_all_meetings()
        assert len(updated) == 1
        assert updated[0].start_time > datetime.now().astimezone()
        assert updated[0].completed is False

    def test_browser_cleanup_on_end(self, tmpdir):
        """When a browser meeting ends, the driver should be quit."""
        schedule_path = tmpdir / "schedule.json"
        config_path = tmpdir / "config.json"
        history_path = tmpdir / "history.json"

        store = MeetingStore(storage_path=str(schedule_path))
        config_mgr = ConfigManager(config_path=config_path)
        config_mgr.save_config(Config(display_name="Test"))
        joiner = MeetingJoiner(config_mgr.load_config(), Mock())

        monitor = MeetingMonitor(store, joiner, config_mgr)
        monitor.meeting_history = MeetingHistory(history_path)

        mock_driver = MagicMock()
        active = ActiveMeeting(
            meeting_id="browser-cleanup",
            title="Browser Meeting",
            join_time=datetime.now().astimezone() - timedelta(minutes=10),
            join_method="browser",
            browser_driver=mock_driver,
        )

        monitor._on_meeting_end(active, "normal")

        mock_driver.quit.assert_called_once()

    def test_permanent_reset_skips_past_days(self, tmpdir):
        """If the service was down for days, reset should skip to the next future occurrence."""
        schedule_path = tmpdir / "schedule.json"
        config_path = tmpdir / "config.json"
        history_path = tmpdir / "history.json"

        store = MeetingStore(storage_path=str(schedule_path))
        config_mgr = ConfigManager(config_path=config_path)
        config_mgr.save_config(Config(display_name="Test"))
        joiner = MeetingJoiner(config_mgr.load_config(), Mock())

        # Meeting was 5 days ago
        five_days_ago = datetime.now().astimezone() - timedelta(days=5)
        meeting = Meeting(
            id="skip-days",
            title="Weekly",
            start_time=five_days_ago,
            zoom_url="https://zoom.us/j/222",
            permanent=True,
        )
        store.add_meeting(meeting)

        monitor = MeetingMonitor(store, joiner, config_mgr)
        monitor.meeting_history = MeetingHistory(history_path)

        active = ActiveMeeting(
            meeting_id="skip-days",
            title="Weekly",
            join_time=five_days_ago,
            join_method="native",
            permanent=True,
        )
        monitor._on_meeting_end(active, "normal")

        updated = store.get_all_meetings()
        assert len(updated) == 1
        # Should be in the future, not just +1 day from 5 days ago
        assert updated[0].start_time > datetime.now().astimezone()


class TestRetryLogic:
    """Test that failed joins are retried before giving up."""

    def test_retry_count_tracked(self):
        """Verify retry counter increments on failure."""
        with tempfile.TemporaryDirectory() as tmpdir:
            schedule_path = Path(tmpdir) / "schedule.json"
            config_path = Path(tmpdir) / "config.json"

            store = MeetingStore(storage_path=str(schedule_path))
            config_mgr = ConfigManager(config_path=config_path)
            config_mgr.save_config(Config(display_name="Test"))

            mock_joiner = Mock()
            mock_joiner.join_meeting.return_value = JoinResult(success=False, error_message="Connection failed")

            meeting = Meeting(
                id="retry-test",
                title="Retry Test",
                start_time=datetime.now(),
                zoom_url="https://zoom.us/j/333",
            )
            store.add_meeting(meeting)

            monitor = MeetingMonitor(store, mock_joiner, config_mgr)

            # First attempt
            monitor._join_with_retry(meeting)
            assert monitor._retry_counts.get("retry-test") == 1

            # Second attempt
            monitor._join_with_retry(meeting)
            assert monitor._retry_counts.get("retry-test") == 2

            # Third attempt - should give up and mark completed
            monitor._join_with_retry(meeting)
            assert "retry-test" not in monitor._retry_counts
