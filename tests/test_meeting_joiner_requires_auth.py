"""Tests for conditional sign-in based on requires_auth field.

Feature: meeting-requires-auth
Validates: Requirements 2.1, 2.2, 2.3
"""

import pytest
from datetime import datetime
from unittest.mock import Mock, MagicMock, patch
from zoom_joiner.models import Meeting, Config
from zoom_joiner.meeting_joiner import MeetingJoiner
from zoom_joiner.credential_manager import CredentialManager


class TestConditionalSignIn:
    """Test conditional sign-in behavior based on requires_auth field."""

    @pytest.fixture
    def config(self):
        return Config(display_name="Test User", audio_muted=True, video_enabled=False, advance_join_minutes=2, join_method="browser")

    @pytest.fixture
    def meeting_with_auth(self):
        return Meeting(id='test-auth', title='Auth Required Meeting', start_time=datetime(2026, 1, 25, 14, 0), zoom_url='https://zoom.us/j/123456789', requires_auth=True)

    @pytest.fixture
    def meeting_without_auth(self):
        return Meeting(id='test-no-auth', title='Public Meeting', start_time=datetime(2026, 1, 25, 15, 0), zoom_url='https://zoom.us/j/987654321', requires_auth=False)

    def test_requires_auth_true_with_credentials(self, config, meeting_with_auth, caplog):
        """Validates: Requirement 2.1"""
        creds = Mock(spec=CredentialManager)
        creds.has_credentials.return_value = True
        creds.get_credentials.return_value = ("test@example.com", "password123")

        joiner = MeetingJoiner(config, creds)

        with patch('zoom_joiner.meeting_joiner.webdriver.Chrome') as mock_chrome:
            mock_driver = MagicMock()
            mock_chrome.return_value = mock_driver

            with patch('zoom_joiner.meeting_joiner.WebDriverWait') as mock_wait:
                mock_wait.return_value.until.return_value = MagicMock()
                mock_driver.find_element.return_value = MagicMock()

                import logging
                with caplog.at_level(logging.INFO, logger="zoom_joiner"):
                    try:
                        joiner._try_browser_join(meeting_with_auth)
                    except Exception:
                        pass

        assert "Meeting requires authentication, attempting sign-in..." in caplog.text
        creds.has_credentials.assert_called_once()

    def test_requires_auth_true_without_credentials(self, config, meeting_with_auth, caplog):
        """Validates: Requirement 2.3"""
        creds = Mock(spec=CredentialManager)
        creds.has_credentials.return_value = False

        joiner = MeetingJoiner(config, creds)

        with patch('zoom_joiner.meeting_joiner.webdriver.Chrome') as mock_chrome:
            mock_driver = MagicMock()
            mock_chrome.return_value = mock_driver

            with patch('zoom_joiner.meeting_joiner.WebDriverWait') as mock_wait:
                mock_wait.return_value.until.return_value = MagicMock()

                import logging
                with caplog.at_level(logging.WARNING, logger="zoom_joiner"):
                    try:
                        joiner._try_browser_join(meeting_with_auth)
                    except Exception:
                        pass

        assert "Meeting requires authentication but no credentials stored" in caplog.text
        creds.has_credentials.assert_called_once()
        creds.get_credentials.assert_not_called()

    def test_requires_auth_false_skips_signin(self, config, meeting_without_auth, caplog):
        """Validates: Requirement 2.2"""
        creds = Mock(spec=CredentialManager)
        creds.has_credentials.return_value = True

        joiner = MeetingJoiner(config, creds)

        with patch('zoom_joiner.meeting_joiner.webdriver.Chrome') as mock_chrome:
            mock_driver = MagicMock()
            mock_chrome.return_value = mock_driver

            with patch('zoom_joiner.meeting_joiner.WebDriverWait') as mock_wait:
                mock_wait.return_value.until.return_value = MagicMock()

                import logging
                with caplog.at_level(logging.INFO, logger="zoom_joiner"):
                    try:
                        joiner._try_browser_join(meeting_without_auth)
                    except Exception:
                        pass

        assert "Meeting does not require authentication, skipping sign-in" in caplog.text
        creds.get_credentials.assert_not_called()

    def test_requires_auth_false_with_no_credentials(self, config, meeting_without_auth, caplog):
        """Validates: Requirement 2.2"""
        creds = Mock(spec=CredentialManager)
        creds.has_credentials.return_value = False

        joiner = MeetingJoiner(config, creds)

        with patch('zoom_joiner.meeting_joiner.webdriver.Chrome') as mock_chrome:
            mock_driver = MagicMock()
            mock_chrome.return_value = mock_driver

            with patch('zoom_joiner.meeting_joiner.WebDriverWait') as mock_wait:
                mock_wait.return_value.until.return_value = MagicMock()

                import logging
                with caplog.at_level(logging.INFO, logger="zoom_joiner"):
                    try:
                        joiner._try_browser_join(meeting_without_auth)
                    except Exception:
                        pass

        assert "Meeting does not require authentication, skipping sign-in" in caplog.text
        creds.get_credentials.assert_not_called()
