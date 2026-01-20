"""Tests for conditional sign-in based on requires_auth field.

Feature: meeting-requires-auth
Validates: Requirements 2.1, 2.2, 2.3
"""

import pytest
from datetime import datetime
from unittest.mock import Mock, MagicMock, patch, call
from zoom_joiner.models import Meeting, Config
from zoom_joiner.meeting_joiner import MeetingJoiner
from zoom_joiner.credential_manager import CredentialManager


class TestConditionalSignIn:
    """Test conditional sign-in behavior based on requires_auth field.
    
    Feature: meeting-requires-auth
    Validates: Requirements 2.1, 2.2, 2.3
    """
    
    @pytest.fixture
    def config(self):
        """Create a test config."""
        return Config(
            display_name="Test User",
            audio_muted=True,
            video_enabled=False,
            advance_join_minutes=2,
            join_method="browser"
        )
    
    @pytest.fixture
    def meeting_with_auth(self):
        """Create a meeting that requires authentication."""
        return Meeting(
            id='test-auth',
            title='Auth Required Meeting',
            start_time=datetime(2026, 1, 25, 14, 0),
            zoom_url='https://zoom.us/j/123456789',
            requires_auth=True
        )
    
    @pytest.fixture
    def meeting_without_auth(self):
        """Create a meeting that does not require authentication."""
        return Meeting(
            id='test-no-auth',
            title='Public Meeting',
            start_time=datetime(2026, 1, 25, 15, 0),
            zoom_url='https://zoom.us/j/987654321',
            requires_auth=False
        )
    
    def test_requires_auth_true_with_credentials(self, config, meeting_with_auth, capsys):
        """Test that sign-in is attempted when requires_auth=True and credentials exist.
        
        Validates: Requirement 2.1
        """
        # Create mock credential manager with credentials
        creds = Mock(spec=CredentialManager)
        creds.has_credentials.return_value = True
        creds.get_credentials.return_value = ("test@example.com", "password123")
        
        joiner = MeetingJoiner(config, creds)
        
        # Mock the browser automation
        with patch('zoom_joiner.meeting_joiner.webdriver.Chrome') as mock_chrome:
            mock_driver = MagicMock()
            mock_chrome.return_value = mock_driver
            
            # Mock the sign-in link element
            mock_sign_in_link = MagicMock()
            mock_driver.find_element.return_value = mock_sign_in_link
            
            # Mock the WebDriverWait and input elements
            with patch('zoom_joiner.meeting_joiner.WebDriverWait') as mock_wait:
                mock_wait_instance = MagicMock()
                mock_wait.return_value = mock_wait_instance
                
                # Mock the name input element
                mock_name_input = MagicMock()
                mock_wait_instance.until.return_value = mock_name_input
                
                # Mock the join button
                mock_join_button = MagicMock()
                
                # Set up the driver to return different elements for different calls
                def find_element_side_effect(by, value):
                    if 'sign in' in value.lower() or 'Sign In' in value:
                        return mock_sign_in_link
                    elif value == 'email':
                        return MagicMock()
                    elif value == 'password':
                        return MagicMock()
                    elif value == 'login_btn':
                        return MagicMock()
                    return MagicMock()
                
                mock_driver.find_element.side_effect = find_element_side_effect
                
                try:
                    result = joiner._try_browser_join(meeting_with_auth)
                except Exception:
                    # Expected to fail due to mocking, but we can check the output
                    pass
        
        # Check that the correct message was printed
        captured = capsys.readouterr()
        assert "Meeting requires authentication, attempting sign-in..." in captured.out
        
        # Verify credentials were checked
        creds.has_credentials.assert_called_once()
    
    def test_requires_auth_true_without_credentials(self, config, meeting_with_auth, capsys):
        """Test that warning is logged when requires_auth=True but no credentials exist.
        
        Validates: Requirement 2.3
        """
        # Create mock credential manager without credentials
        creds = Mock(spec=CredentialManager)
        creds.has_credentials.return_value = False
        
        joiner = MeetingJoiner(config, creds)
        
        # Mock the browser automation
        with patch('zoom_joiner.meeting_joiner.webdriver.Chrome') as mock_chrome:
            mock_driver = MagicMock()
            mock_chrome.return_value = mock_driver
            
            # Mock the WebDriverWait and input elements
            with patch('zoom_joiner.meeting_joiner.WebDriverWait') as mock_wait:
                mock_wait_instance = MagicMock()
                mock_wait.return_value = mock_wait_instance
                
                # Mock the name input element
                mock_name_input = MagicMock()
                mock_wait_instance.until.return_value = mock_name_input
                
                try:
                    result = joiner._try_browser_join(meeting_with_auth)
                except Exception:
                    # Expected to fail due to mocking, but we can check the output
                    pass
        
        # Check that the warning messages were printed
        captured = capsys.readouterr()
        assert "Warning: Meeting requires authentication but no credentials stored" in captured.out
        assert "Continuing without authentication..." in captured.out
        
        # Verify credentials were checked
        creds.has_credentials.assert_called_once()
        # Verify get_credentials was NOT called
        creds.get_credentials.assert_not_called()
    
    def test_requires_auth_false_skips_signin(self, config, meeting_without_auth, capsys):
        """Test that sign-in is skipped when requires_auth=False.
        
        Validates: Requirement 2.2
        """
        # Create mock credential manager (doesn't matter if it has credentials)
        creds = Mock(spec=CredentialManager)
        creds.has_credentials.return_value = True
        
        joiner = MeetingJoiner(config, creds)
        
        # Mock the browser automation
        with patch('zoom_joiner.meeting_joiner.webdriver.Chrome') as mock_chrome:
            mock_driver = MagicMock()
            mock_chrome.return_value = mock_driver
            
            # Mock the WebDriverWait and input elements
            with patch('zoom_joiner.meeting_joiner.WebDriverWait') as mock_wait:
                mock_wait_instance = MagicMock()
                mock_wait.return_value = mock_wait_instance
                
                # Mock the name input element
                mock_name_input = MagicMock()
                mock_wait_instance.until.return_value = mock_name_input
                
                try:
                    result = joiner._try_browser_join(meeting_without_auth)
                except Exception:
                    # Expected to fail due to mocking, but we can check the output
                    pass
        
        # Check that the correct message was printed
        captured = capsys.readouterr()
        assert "Meeting does not require authentication, skipping sign-in" in captured.out
        
        # Verify credentials were NOT checked (since we skip sign-in entirely)
        # Note: has_credentials might still be called, but get_credentials should not be
        creds.get_credentials.assert_not_called()
    
    def test_requires_auth_false_with_no_credentials(self, config, meeting_without_auth, capsys):
        """Test that sign-in is skipped when requires_auth=False even without credentials.
        
        Validates: Requirement 2.2
        """
        # Create mock credential manager without credentials
        creds = Mock(spec=CredentialManager)
        creds.has_credentials.return_value = False
        
        joiner = MeetingJoiner(config, creds)
        
        # Mock the browser automation
        with patch('zoom_joiner.meeting_joiner.webdriver.Chrome') as mock_chrome:
            mock_driver = MagicMock()
            mock_chrome.return_value = mock_driver
            
            # Mock the WebDriverWait and input elements
            with patch('zoom_joiner.meeting_joiner.WebDriverWait') as mock_wait:
                mock_wait_instance = MagicMock()
                mock_wait.return_value = mock_wait_instance
                
                # Mock the name input element
                mock_name_input = MagicMock()
                mock_wait_instance.until.return_value = mock_name_input
                
                try:
                    result = joiner._try_browser_join(meeting_without_auth)
                except Exception:
                    # Expected to fail due to mocking, but we can check the output
                    pass
        
        # Check that the correct message was printed
        captured = capsys.readouterr()
        assert "Meeting does not require authentication, skipping sign-in" in captured.out
        
        # Verify get_credentials was NOT called
        creds.get_credentials.assert_not_called()
