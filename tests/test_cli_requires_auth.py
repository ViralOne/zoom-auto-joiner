"""Tests for the --requires-auth CLI flag.

Feature: meeting-requires-auth
"""

import pytest
from datetime import datetime
from zoom_joiner.models import Meeting
from zoom_joiner.meeting_store import MeetingStore
import tempfile
from pathlib import Path


class TestRequiresAuthFlag:
    """Test the --requires-auth flag functionality.
    
    Feature: meeting-requires-auth
    Validates: Requirements 1.1, 1.2, 1.3
    """
    
    def test_meeting_creation_with_requires_auth_true(self):
        """Test creating a Meeting object with requires_auth=True.
        
        Validates: Requirements 1.1, 1.2, 1.3
        """
        meeting = Meeting(
            id='test-123',
            title='Test Meeting',
            start_time=datetime(2026, 1, 25, 14, 0),
            zoom_url='https://zoom.us/j/123456789',
            requires_auth=True
        )
        
        assert meeting.requires_auth is True
        assert meeting.title == 'Test Meeting'
    
    def test_meeting_creation_with_requires_auth_false(self):
        """Test creating a Meeting object with requires_auth=False.
        
        Validates: Requirements 1.2
        """
        meeting = Meeting(
            id='test-456',
            title='Public Meeting',
            start_time=datetime(2026, 1, 25, 15, 0),
            zoom_url='https://zoom.us/j/987654321',
            requires_auth=False
        )
        
        assert meeting.requires_auth is False
        assert meeting.title == 'Public Meeting'
    
    def test_meeting_creation_default_requires_auth(self):
        """Test that requires_auth defaults to False when not specified.
        
        Validates: Requirements 1.2
        """
        meeting = Meeting(
            id='test-789',
            title='Default Meeting',
            start_time=datetime(2026, 1, 25, 16, 0),
            zoom_url='https://zoom.us/j/111222333'
        )
        
        assert meeting.requires_auth is False
    
    def test_meeting_store_saves_requires_auth(self):
        """Test that MeetingStore correctly saves and loads requires_auth field.
        
        Validates: Requirements 1.3, 1.4
        """
        with tempfile.TemporaryDirectory() as tmpdir:
            storage_file = Path(tmpdir) / "test_schedule.json"
            store = MeetingStore(storage_file)
            
            # Create a meeting with requires_auth=True
            meeting = Meeting(
                id='test-auth',
                title='Auth Required Meeting',
                start_time=datetime(2026, 1, 25, 14, 0),
                zoom_url='https://zoom.us/j/123456789',
                requires_auth=True
            )
            
            # Add and save
            store.add_meeting(meeting)
            
            # Create a new store instance and load
            store2 = MeetingStore(storage_file)
            loaded_meetings = store2.get_all_meetings()
            
            assert len(loaded_meetings) == 1
            assert loaded_meetings[0].requires_auth is True
            assert loaded_meetings[0].title == 'Auth Required Meeting'
    
    def test_meeting_store_saves_requires_auth_false(self):
        """Test that MeetingStore correctly saves requires_auth=False.
        
        Validates: Requirements 1.4
        """
        with tempfile.TemporaryDirectory() as tmpdir:
            storage_file = Path(tmpdir) / "test_schedule.json"
            store = MeetingStore(storage_file)
            
            # Create a meeting with requires_auth=False
            meeting = Meeting(
                id='test-no-auth',
                title='Public Meeting',
                start_time=datetime(2026, 1, 25, 15, 0),
                zoom_url='https://zoom.us/j/987654321',
                requires_auth=False
            )
            
            # Add and save
            store.add_meeting(meeting)
            
            # Create a new store instance and load
            store2 = MeetingStore(storage_file)
            loaded_meetings = store2.get_all_meetings()
            
            assert len(loaded_meetings) == 1
            assert loaded_meetings[0].requires_auth is False
            assert loaded_meetings[0].title == 'Public Meeting'



class TestListMeetingsDisplay:
    """Test the schedule list command displays authentication status.
    
    Feature: meeting-requires-auth
    Validates: Requirements 3.1, 3.2
    """
    
    def test_list_displays_auth_required(self):
        """Test that list command shows '🔐 Authentication Required' for auth meetings.
        
        Validates: Requirements 3.1, 3.2
        """
        from click.testing import CliRunner
        from zoom_joiner.cli import cli
        import tempfile
        from pathlib import Path
        
        with tempfile.TemporaryDirectory() as tmpdir:
            storage_file = Path(tmpdir) / "test_schedule.json"
            
            # Create a meeting store with a meeting that requires auth
            store = MeetingStore(storage_file)
            meeting = Meeting(
                id='test-auth-display',
                title='Auth Meeting',
                start_time=datetime(2026, 1, 25, 14, 0),
                zoom_url='https://zoom.us/j/123456789',
                requires_auth=True
            )
            store.add_meeting(meeting)
            
            # Mock the get_meeting_store to return our test store
            import zoom_joiner.cli as cli_module
            original_get_store = cli_module.get_meeting_store
            cli_module.get_meeting_store = lambda: store
            
            try:
                runner = CliRunner()
                result = runner.invoke(cli, ['schedule', 'list'])
                
                # Check that the output contains the auth indicator
                assert '🔐 Authentication Required' in result.output
                assert 'Auth Meeting' in result.output
                assert result.exit_code == 0
            finally:
                # Restore original function
                cli_module.get_meeting_store = original_get_store
    
    def test_list_displays_public_no_auth(self):
        """Test that list command shows '○ Public (No Auth)' for public meetings.
        
        Validates: Requirements 3.1, 3.2
        """
        from click.testing import CliRunner
        from zoom_joiner.cli import cli
        import tempfile
        from pathlib import Path
        
        with tempfile.TemporaryDirectory() as tmpdir:
            storage_file = Path(tmpdir) / "test_schedule.json"
            
            # Create a meeting store with a public meeting
            store = MeetingStore(storage_file)
            meeting = Meeting(
                id='test-public-display',
                title='Public Meeting',
                start_time=datetime(2026, 1, 25, 15, 0),
                zoom_url='https://zoom.us/j/987654321',
                requires_auth=False
            )
            store.add_meeting(meeting)
            
            # Mock the get_meeting_store to return our test store
            import zoom_joiner.cli as cli_module
            original_get_store = cli_module.get_meeting_store
            cli_module.get_meeting_store = lambda: store
            
            try:
                runner = CliRunner()
                result = runner.invoke(cli, ['schedule', 'list'])
                
                # Check that the output contains the public indicator
                assert '○ Public (No Auth)' in result.output
                assert 'Public Meeting' in result.output
                assert result.exit_code == 0
            finally:
                # Restore original function
                cli_module.get_meeting_store = original_get_store
    
    def test_list_displays_both_auth_types(self):
        """Test that list command correctly displays both auth types in same output.
        
        Validates: Requirements 3.1, 3.2
        """
        from click.testing import CliRunner
        from zoom_joiner.cli import cli
        import tempfile
        from pathlib import Path
        
        with tempfile.TemporaryDirectory() as tmpdir:
            storage_file = Path(tmpdir) / "test_schedule.json"
            
            # Create a meeting store with both types of meetings
            store = MeetingStore(storage_file)
            
            auth_meeting = Meeting(
                id='test-auth',
                title='Auth Meeting',
                start_time=datetime(2026, 1, 25, 14, 0),
                zoom_url='https://zoom.us/j/123456789',
                requires_auth=True
            )
            
            public_meeting = Meeting(
                id='test-public',
                title='Public Meeting',
                start_time=datetime(2026, 1, 25, 15, 0),
                zoom_url='https://zoom.us/j/987654321',
                requires_auth=False
            )
            
            store.add_meeting(auth_meeting)
            store.add_meeting(public_meeting)
            
            # Mock the get_meeting_store to return our test store
            import zoom_joiner.cli as cli_module
            original_get_store = cli_module.get_meeting_store
            cli_module.get_meeting_store = lambda: store
            
            try:
                runner = CliRunner()
                result = runner.invoke(cli, ['schedule', 'list'])
                
                # Check that both indicators are present
                assert '🔐 Authentication Required' in result.output
                assert '○ Public (No Auth)' in result.output
                assert 'Auth Meeting' in result.output
                assert 'Public Meeting' in result.output
                assert result.exit_code == 0
            finally:
                # Restore original function
                cli_module.get_meeting_store = original_get_store
