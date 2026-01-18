"""Property-based tests for data models.

Feature: zoom-meeting-auto-joiner
"""

import pytest
from datetime import datetime, timedelta
from hypothesis import given, strategies as st
from zoom_joiner.models import Meeting, Config


# Custom strategies for generating test data
@st.composite
def valid_meeting_data(draw):
    """Generate valid meeting data for property testing."""
    meeting_id = draw(st.text(min_size=1, max_size=50).filter(lambda x: x.strip()))
    title = draw(st.text(min_size=1, max_size=100).filter(lambda x: x.strip()))
    start_time = draw(st.datetimes(
        min_value=datetime(2020, 1, 1),
        max_value=datetime(2030, 12, 31)
    ))
    zoom_url = draw(st.text(min_size=1, max_size=200).filter(lambda x: x.strip()))
    password = draw(st.one_of(st.none(), st.text(min_size=1, max_size=50)))
    completed = draw(st.booleans())
    display_name = draw(st.one_of(st.none(), st.text(min_size=1, max_size=100).filter(lambda x: x.strip())))
    
    return {
        'id': meeting_id,
        'title': title,
        'start_time': start_time,
        'zoom_url': zoom_url,
        'password': password,
        'completed': completed,
        'display_name': display_name
    }


@st.composite
def invalid_meeting_data(draw):
    """Generate invalid meeting data (missing required fields)."""
    # Choose which field to make invalid
    invalid_field = draw(st.sampled_from(['id', 'title', 'zoom_url', 'start_time']))
    
    # Start with valid data
    meeting_id = draw(st.text(min_size=1, max_size=50).filter(lambda x: x.strip()))
    title = draw(st.text(min_size=1, max_size=100).filter(lambda x: x.strip()))
    start_time = draw(st.datetimes(
        min_value=datetime(2020, 1, 1),
        max_value=datetime(2030, 12, 31)
    ))
    zoom_url = draw(st.text(min_size=1, max_size=200).filter(lambda x: x.strip()))
    
    # Make the chosen field invalid
    if invalid_field == 'id':
        meeting_id = ''
    elif invalid_field == 'title':
        title = ''
    elif invalid_field == 'zoom_url':
        zoom_url = ''
    elif invalid_field == 'start_time':
        start_time = None
    
    return {
        'id': meeting_id,
        'title': title,
        'start_time': start_time,
        'zoom_url': zoom_url,
        'password': None,
        'completed': False
    }


class TestMeetingValidation:
    """Property-based tests for Meeting validation.
    
    Feature: zoom-meeting-auto-joiner, Property 2: Meeting Validation
    Validates: Requirements 1.3
    """
    
    @given(valid_meeting_data())
    def test_valid_meeting_creation(self, meeting_data):
        """Property 2: Meeting Validation - Valid meetings should be accepted.
        
        For any meeting entry with both time and Zoom link, validation should
        correctly accept the entry.
        
        Validates: Requirements 1.3
        """
        # Valid meeting data should create a Meeting without raising an exception
        meeting = Meeting(**meeting_data)
        
        # Verify all fields are set correctly
        assert meeting.id == meeting_data['id']
        assert meeting.title == meeting_data['title']
        assert meeting.start_time == meeting_data['start_time']
        assert meeting.zoom_url == meeting_data['zoom_url']
        assert meeting.password == meeting_data['password']
        assert meeting.completed == meeting_data['completed']
    
    @given(invalid_meeting_data())
    def test_invalid_meeting_rejection(self, meeting_data):
        """Property 2: Meeting Validation - Invalid meetings should be rejected.
        
        For any meeting entry missing required fields (time or Zoom link),
        validation should correctly reject the entry.
        
        Validates: Requirements 1.3
        """
        # Invalid meeting data should raise ValueError or TypeError
        with pytest.raises((ValueError, TypeError)):
            Meeting(**meeting_data)
    
    def test_meeting_missing_id(self):
        """Edge case: Meeting with empty id should be rejected."""
        with pytest.raises(ValueError, match="id cannot be empty"):
            Meeting(
                id='',
                title='Test Meeting',
                start_time=datetime.now(),
                zoom_url='https://zoom.us/j/123456789'
            )
    
    def test_meeting_missing_title(self):
        """Edge case: Meeting with empty title should be rejected."""
        with pytest.raises(ValueError, match="title cannot be empty"):
            Meeting(
                id='meeting-1',
                title='',
                start_time=datetime.now(),
                zoom_url='https://zoom.us/j/123456789'
            )
    
    def test_meeting_missing_start_time(self):
        """Edge case: Meeting with None start_time should be rejected."""
        with pytest.raises(ValueError, match="start_time is required"):
            Meeting(
                id='meeting-1',
                title='Test Meeting',
                start_time=None,
                zoom_url='https://zoom.us/j/123456789'
            )
    
    def test_meeting_missing_zoom_url(self):
        """Edge case: Meeting with empty zoom_url should be rejected."""
        with pytest.raises(ValueError, match="zoom_url cannot be empty"):
            Meeting(
                id='meeting-1',
                title='Test Meeting',
                start_time=datetime.now(),
                zoom_url=''
            )
    
    def test_meeting_invalid_start_time_type(self):
        """Edge case: Meeting with non-datetime start_time should be rejected."""
        with pytest.raises(TypeError, match="start_time must be a datetime object"):
            Meeting(
                id='meeting-1',
                title='Test Meeting',
                start_time='2026-01-20 09:00:00',  # String instead of datetime
                zoom_url='https://zoom.us/j/123456789'
            )


class TestMeetingCreation:
    """Unit tests for Meeting creation with valid data.
    
    Requirements: 1.3
    """
    
    def test_meeting_creation_with_all_fields(self):
        """Test creating a meeting with all fields specified."""
        start_time = datetime(2026, 1, 20, 9, 0, 0)
        meeting = Meeting(
            id='meeting-1',
            title='Team Standup',
            start_time=start_time,
            zoom_url='https://zoom.us/j/123456789',
            password='abc123',
            completed=False
        )
        
        assert meeting.id == 'meeting-1'
        assert meeting.title == 'Team Standup'
        assert meeting.start_time == start_time
        assert meeting.zoom_url == 'https://zoom.us/j/123456789'
        assert meeting.password == 'abc123'
        assert meeting.completed is False
    
    def test_meeting_creation_with_defaults(self):
        """Test creating a meeting with default values for optional fields."""
        start_time = datetime(2026, 1, 20, 14, 30, 0)
        meeting = Meeting(
            id='meeting-2',
            title='Client Review',
            start_time=start_time,
            zoom_url='https://zoom.us/j/987654321'
        )
        
        assert meeting.id == 'meeting-2'
        assert meeting.title == 'Client Review'
        assert meeting.start_time == start_time
        assert meeting.zoom_url == 'https://zoom.us/j/987654321'
        assert meeting.password is None
        assert meeting.completed is False
    
    def test_meeting_creation_without_password(self):
        """Test creating a meeting without a password."""
        start_time = datetime(2026, 1, 21, 10, 0, 0)
        meeting = Meeting(
            id='meeting-3',
            title='All Hands',
            start_time=start_time,
            zoom_url='https://zoom.us/j/111222333',
            password=None,
            completed=False
        )
        
        assert meeting.password is None
    
    def test_meeting_creation_marked_completed(self):
        """Test creating a meeting that is already marked as completed."""
        start_time = datetime(2026, 1, 19, 15, 0, 0)
        meeting = Meeting(
            id='meeting-4',
            title='Past Meeting',
            start_time=start_time,
            zoom_url='https://zoom.us/j/444555666',
            completed=True
        )
        
        assert meeting.completed is True


class TestConfigCreation:
    """Unit tests for Config creation with defaults.
    
    Requirements: 4.1, 4.2, 4.3, 4.4
    """
    
    def test_config_creation_with_all_fields(self):
        """Test creating a config with all fields specified."""
        config = Config(
            display_name='John Doe',
            audio_muted=True,
            video_enabled=False,
            advance_join_minutes=2,
            auto_start=False
        )
        
        assert config.display_name == 'John Doe'
        assert config.audio_muted is True
        assert config.video_enabled is False
        assert config.advance_join_minutes == 2
        assert config.auto_start is False
    
    def test_config_creation_with_defaults(self):
        """Test creating a config with default values."""
        config = Config(display_name='Jane Smith')
        
        assert config.display_name == 'Jane Smith'
        assert config.audio_muted is True  # Default
        assert config.video_enabled is False  # Default
        assert config.advance_join_minutes == 2  # Default
        assert config.auto_start is False  # Default
    
    def test_config_creation_custom_audio_video(self):
        """Test creating a config with custom audio/video settings."""
        config = Config(
            display_name='Bob Johnson',
            audio_muted=False,
            video_enabled=True
        )
        
        assert config.audio_muted is False
        assert config.video_enabled is True
        assert config.advance_join_minutes == 2  # Still default
    
    def test_config_creation_custom_advance_time(self):
        """Test creating a config with custom advance join time."""
        config = Config(
            display_name='Alice Williams',
            advance_join_minutes=5
        )
        
        assert config.advance_join_minutes == 5
        assert config.audio_muted is True  # Still default
    
    def test_config_creation_auto_start_enabled(self):
        """Test creating a config with auto-start enabled."""
        config = Config(
            display_name='Charlie Brown',
            auto_start=True
        )
        
        assert config.auto_start is True
    
    def test_config_validation_empty_display_name(self):
        """Test that config rejects empty display name."""
        with pytest.raises(ValueError, match="display_name cannot be empty"):
            Config(display_name='')
    
    def test_config_validation_invalid_audio_muted_type(self):
        """Test that config rejects non-boolean audio_muted."""
        with pytest.raises(TypeError, match="audio_muted must be a boolean"):
            Config(display_name='Test User', audio_muted='yes')
    
    def test_config_validation_invalid_video_enabled_type(self):
        """Test that config rejects non-boolean video_enabled."""
        with pytest.raises(TypeError, match="video_enabled must be a boolean"):
            Config(display_name='Test User', video_enabled=1)
    
    def test_config_validation_invalid_advance_join_minutes_type(self):
        """Test that config rejects non-integer advance_join_minutes."""
        with pytest.raises(TypeError, match="advance_join_minutes must be an integer"):
            Config(display_name='Test User', advance_join_minutes='2')
    
    def test_config_validation_negative_advance_join_minutes(self):
        """Test that config rejects negative advance_join_minutes."""
        with pytest.raises(ValueError, match="advance_join_minutes cannot be negative"):
            Config(display_name='Test User', advance_join_minutes=-1)
    
    def test_config_validation_invalid_auto_start_type(self):
        """Test that config rejects non-boolean auto_start."""
        with pytest.raises(TypeError, match="auto_start must be a boolean"):
            Config(display_name='Test User', auto_start='true')


class TestMeetingDisplayName:
    """Test meeting display_name feature."""
    
    def test_meeting_with_custom_display_name(self):
        """Test that meeting can have a custom display name."""
        meeting = Meeting(
            id='test-123',
            title='Client Call',
            start_time=datetime.now(),
            zoom_url='https://zoom.us/j/123',
            display_name='John Smith'
        )
        assert meeting.display_name == 'John Smith'
    
    def test_meeting_without_display_name(self):
        """Test that meeting can be created without display name."""
        meeting = Meeting(
            id='test-123',
            title='Team Meeting',
            start_time=datetime.now(),
            zoom_url='https://zoom.us/j/123'
        )
        assert meeting.display_name is None
    
    def test_meeting_display_name_optional(self):
        """Test that display_name is truly optional."""
        meeting = Meeting(
            id='test-123',
            title='Daily Standup',
            start_time=datetime.now(),
            zoom_url='https://zoom.us/j/123',
            password='abc123',
            permanent=True
        )
        assert meeting.display_name is None
        assert meeting.permanent is True
