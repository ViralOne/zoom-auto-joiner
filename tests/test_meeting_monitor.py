"""Property-based tests and unit tests for MeetingMonitor.

Feature: zoom-meeting-auto-joiner
"""

import pytest
import tempfile
import signal
import time
from pathlib import Path
from datetime import datetime, timedelta
from hypothesis import given, strategies as st, settings
from zoom_joiner.meeting_monitor import MeetingMonitor
from zoom_joiner.meeting_store import MeetingStore
from zoom_joiner.meeting_joiner import MeetingJoiner
from zoom_joiner.config_manager import ConfigManager
from zoom_joiner.models import Meeting, Config


# Custom strategies for generating test data
@st.composite
def valid_meeting_list(draw):
    """Generate a list of valid meetings for property testing."""
    num_meetings = draw(st.integers(min_value=1, max_value=5))
    meetings = []
    
    base_time = datetime.now()
    
    for i in range(num_meetings):
        meeting_id = f"meeting-{i}"
        title = draw(st.text(min_size=1, max_size=50).filter(lambda x: x.strip()))
        # Generate meetings at various times (past, present, future)
        time_offset = draw(st.integers(min_value=-60, max_value=120))
        start_time = base_time + timedelta(minutes=time_offset)
        zoom_url = f"https://zoom.us/j/{draw(st.integers(min_value=100000000, max_value=999999999))}"
        password = draw(st.one_of(st.none(), st.text(min_size=1, max_size=20)))
        completed = draw(st.booleans())
        
        meeting = Meeting(
            id=meeting_id,
            title=title,
            start_time=start_time,
            zoom_url=zoom_url,
            password=password,
            completed=completed
        )
        meetings.append(meeting)
    
    return meetings


@st.composite
def valid_config_for_monitor(draw):
    """Generate valid config data for monitor testing."""
    display_name = draw(st.text(min_size=1, max_size=50).filter(lambda x: x.strip()))
    audio_muted = draw(st.booleans())
    video_enabled = draw(st.booleans())
    advance_join_minutes = draw(st.integers(min_value=1, max_value=10))
    auto_start = draw(st.booleans())
    
    return Config(
        display_name=display_name,
        audio_muted=audio_muted,
        video_enabled=video_enabled,
        advance_join_minutes=advance_join_minutes,
        auto_start=auto_start
    )


class TestGracefulShutdown:
    """Property-based tests for graceful shutdown state preservation.
    
    Feature: zoom-meeting-auto-joiner, Property 17: Graceful Shutdown State Preservation
    Validates: Requirements 8.5
    """
    
    @given(valid_meeting_list(), valid_config_for_monitor())
    @settings(max_examples=20, deadline=None)
    def test_graceful_shutdown_preserves_state(self, meetings, config):
        """Property 17: Graceful Shutdown State Preservation.
        
        For any system state at shutdown time, restarting the system should
        restore the schedule and configuration without loss.
        
        Validates: Requirements 8.5
        """
        with tempfile.TemporaryDirectory() as tmpdir:
            # Set up paths for storage
            schedule_path = Path(tmpdir) / "schedule.json"
            config_path = Path(tmpdir) / "config.json"
            
            # Create initial components with state
            store = MeetingStore(storage_path=str(schedule_path))
            config_manager = ConfigManager(config_path=config_path)
            joiner = MeetingJoiner(config_manager, None)  # No creds needed for this test
            
            # Add meetings to the store
            for meeting in meetings:
                store.add_meeting(meeting)
            
            # Save configuration
            config_manager.save_config(config)
            
            # Create and start monitor
            monitor = MeetingMonitor(store, joiner, config_manager)
            monitor.start()
            
            # Let it run briefly
            time.sleep(0.1)
            
            # Perform graceful shutdown
            monitor._graceful_shutdown()
            
            # Verify monitor stopped
            assert not monitor.is_running()
            
            # Create new components to simulate restart
            new_store = MeetingStore(storage_path=str(schedule_path))
            new_config_manager = ConfigManager(config_path=config_path)
            
            # Verify all meetings were preserved
            restored_meetings = new_store.get_all_meetings()
            assert len(restored_meetings) == len(meetings)
            
            # Verify each meeting's data is preserved
            for original, restored in zip(
                sorted(meetings, key=lambda m: m.id),
                sorted(restored_meetings, key=lambda m: m.id)
            ):
                assert restored.id == original.id
                assert restored.title == original.title
                assert restored.start_time == original.start_time
                assert restored.zoom_url == original.zoom_url
                assert restored.password == original.password
                assert restored.completed == original.completed
            
            # Verify configuration was preserved
            restored_config = new_config_manager.load_config()
            assert restored_config.display_name == config.display_name
            assert restored_config.audio_muted == config.audio_muted
            assert restored_config.video_enabled == config.video_enabled
            assert restored_config.advance_join_minutes == config.advance_join_minutes
            assert restored_config.auto_start == config.auto_start
