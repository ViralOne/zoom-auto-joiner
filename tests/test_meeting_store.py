"""Tests for MeetingStore serialization and storage."""

import json
import tempfile
from datetime import datetime
from pathlib import Path

import pytest

from zoom_joiner.meeting_store import MeetingStore
from zoom_joiner.models import Meeting


class TestMeetingStoreSerialization:
    """Test serialization and deserialization of meetings."""
    
    def test_save_and_load_meeting_with_requires_auth_true(self):
        """Test that requires_auth=True is properly saved and loaded."""
        with tempfile.TemporaryDirectory() as tmpdir:
            storage_path = Path(tmpdir) / "schedule.json"
            store = MeetingStore(storage_path=str(storage_path))
            
            # Create a meeting with requires_auth=True
            meeting = Meeting(
                id="test-meeting-1",
                title="Test Meeting",
                start_time=datetime(2026, 1, 20, 14, 0),
                zoom_url="https://zoom.us/j/123456789",
                requires_auth=True
            )
            
            # Add the meeting (this should save it)
            store.add_meeting(meeting)
            
            # Verify the JSON file contains requires_auth
            with open(storage_path, 'r') as f:
                data = json.load(f)
            
            assert len(data['meetings']) == 1
            assert data['meetings'][0]['requires_auth'] is True
            
            # Create a new store instance to test loading
            new_store = MeetingStore(storage_path=str(storage_path))
            meetings = new_store.get_all_meetings()
            
            assert len(meetings) == 1
            assert meetings[0].requires_auth is True
    
    def test_save_and_load_meeting_with_requires_auth_false(self):
        """Test that requires_auth=False is properly saved and loaded."""
        with tempfile.TemporaryDirectory() as tmpdir:
            storage_path = Path(tmpdir) / "schedule.json"
            store = MeetingStore(storage_path=str(storage_path))
            
            # Create a meeting with requires_auth=False (explicit)
            meeting = Meeting(
                id="test-meeting-2",
                title="Public Meeting",
                start_time=datetime(2026, 1, 20, 9, 0),
                zoom_url="https://zoom.us/j/987654321",
                requires_auth=False
            )
            
            # Add the meeting
            store.add_meeting(meeting)
            
            # Verify the JSON file contains requires_auth
            with open(storage_path, 'r') as f:
                data = json.load(f)
            
            assert len(data['meetings']) == 1
            assert data['meetings'][0]['requires_auth'] is False
            
            # Create a new store instance to test loading
            new_store = MeetingStore(storage_path=str(storage_path))
            meetings = new_store.get_all_meetings()
            
            assert len(meetings) == 1
            assert meetings[0].requires_auth is False
    
    def test_save_and_load_meeting_with_default_requires_auth(self):
        """Test that meetings created without specifying requires_auth default to False."""
        with tempfile.TemporaryDirectory() as tmpdir:
            storage_path = Path(tmpdir) / "schedule.json"
            store = MeetingStore(storage_path=str(storage_path))
            
            # Create a meeting without specifying requires_auth (uses default)
            meeting = Meeting(
                id="test-meeting-3",
                title="Default Meeting",
                start_time=datetime(2026, 1, 20, 10, 0),
                zoom_url="https://zoom.us/j/111222333"
            )
            
            # Add the meeting
            store.add_meeting(meeting)
            
            # Verify the JSON file contains requires_auth with default value
            with open(storage_path, 'r') as f:
                data = json.load(f)
            
            assert len(data['meetings']) == 1
            assert data['meetings'][0]['requires_auth'] is False
            
            # Create a new store instance to test loading
            new_store = MeetingStore(storage_path=str(storage_path))
            meetings = new_store.get_all_meetings()
            
            assert len(meetings) == 1
            assert meetings[0].requires_auth is False
    
    def test_backward_compatibility_load_json_without_requires_auth(self):
        """Test that old JSON files without requires_auth field can be loaded."""
        with tempfile.TemporaryDirectory() as tmpdir:
            storage_path = Path(tmpdir) / "schedule.json"
            
            # Create a JSON file manually without requires_auth field (simulating old format)
            old_format_data = {
                "meetings": [
                    {
                        "id": "old-meeting-1",
                        "title": "Old Format Meeting",
                        "start_time": "2026-01-20T15:00:00",
                        "zoom_url": "https://zoom.us/j/444555666",
                        "password": None,
                        "completed": False,
                        "permanent": True
                        # Note: requires_auth is intentionally missing
                    }
                ]
            }
            
            with open(storage_path, 'w') as f:
                json.dump(old_format_data, f, indent=2)
            
            # Load the old format file
            store = MeetingStore(storage_path=str(storage_path))
            meetings = store.get_all_meetings()
            
            # Verify the meeting was loaded and requires_auth defaults to False
            assert len(meetings) == 1
            assert meetings[0].id == "old-meeting-1"
            assert meetings[0].title == "Old Format Meeting"
            assert meetings[0].requires_auth is False  # Should default to False
            
            # Verify that saving the meeting adds the requires_auth field
            store._save_to_storage()
            
            with open(storage_path, 'r') as f:
                updated_data = json.load(f)
            
            assert 'requires_auth' in updated_data['meetings'][0]
            assert updated_data['meetings'][0]['requires_auth'] is False
    
    def test_backward_compatibility_multiple_meetings_without_requires_auth(self):
        """Test that multiple meetings without requires_auth field all default to False.
        
        Feature: meeting-requires-auth
        Validates: Requirement 1.4
        """
        with tempfile.TemporaryDirectory() as tmpdir:
            storage_path = Path(tmpdir) / "schedule.json"
            
            # Create a JSON file with multiple meetings, none having requires_auth field
            old_format_data = {
                "meetings": [
                    {
                        "id": "old-meeting-1",
                        "title": "Team Standup",
                        "start_time": "2026-01-20T09:00:00",
                        "zoom_url": "https://zoom.us/j/111111111",
                        "password": None,
                        "completed": False,
                        "permanent": True,
                        "display_name": "John Doe"
                        # Note: requires_auth is intentionally missing
                    },
                    {
                        "id": "old-meeting-2",
                        "title": "Client Call",
                        "start_time": "2026-01-20T14:00:00",
                        "zoom_url": "https://zoom.us/j/222222222",
                        "password": "secret123",
                        "completed": False,
                        "permanent": False,
                        "display_name": None
                        # Note: requires_auth is intentionally missing
                    },
                    {
                        "id": "old-meeting-3",
                        "title": "Weekly Review",
                        "start_time": "2026-01-20T16:00:00",
                        "zoom_url": "https://zoom.us/j/333333333",
                        "password": None,
                        "completed": True,
                        "permanent": True,
                        "display_name": "Jane Smith"
                        # Note: requires_auth is intentionally missing
                    }
                ]
            }
            
            with open(storage_path, 'w') as f:
                json.dump(old_format_data, f, indent=2)
            
            # Load the old format file
            store = MeetingStore(storage_path=str(storage_path))
            meetings = store.get_all_meetings()
            
            # Verify all meetings were loaded
            assert len(meetings) == 3
            
            # Verify ALL meetings default to requires_auth=False
            for meeting in meetings:
                assert meeting.requires_auth is False, f"Meeting {meeting.id} should have requires_auth=False"
            
            # Verify specific meeting details to ensure proper loading
            meeting_by_id = {m.id: m for m in meetings}
            
            assert meeting_by_id["old-meeting-1"].title == "Team Standup"
            assert meeting_by_id["old-meeting-1"].requires_auth is False
            
            assert meeting_by_id["old-meeting-2"].title == "Client Call"
            assert meeting_by_id["old-meeting-2"].password == "secret123"
            assert meeting_by_id["old-meeting-2"].requires_auth is False
            
            assert meeting_by_id["old-meeting-3"].title == "Weekly Review"
            assert meeting_by_id["old-meeting-3"].completed is True
            assert meeting_by_id["old-meeting-3"].requires_auth is False
            
            # Verify that saving adds the requires_auth field to all meetings
            store._save_to_storage()
            
            with open(storage_path, 'r') as f:
                updated_data = json.load(f)
            
            assert len(updated_data['meetings']) == 3
            for meeting_data in updated_data['meetings']:
                assert 'requires_auth' in meeting_data
                assert meeting_data['requires_auth'] is False
