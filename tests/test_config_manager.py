"""Property-based tests and unit tests for ConfigManager.

Feature: zoom-meeting-auto-joiner
"""

import pytest
import tempfile
import json
from pathlib import Path
from hypothesis import given, strategies as st
from zoom_joiner.config_manager import ConfigManager
from zoom_joiner.models import Config


# Custom strategies for generating test data
@st.composite
def valid_config_data(draw):
    """Generate valid config data for property testing."""
    display_name = draw(st.text(min_size=1, max_size=100).filter(lambda x: x.strip()))
    audio_muted = draw(st.booleans())
    video_enabled = draw(st.booleans())
    advance_join_minutes = draw(st.integers(min_value=0, max_value=60))
    auto_start = draw(st.booleans())
    
    return Config(
        display_name=display_name,
        audio_muted=audio_muted,
        video_enabled=video_enabled,
        advance_join_minutes=advance_join_minutes,
        auto_start=auto_start
    )


class TestConfigurationPersistence:
    """Property-based tests for configuration persistence.
    
    Feature: zoom-meeting-auto-joiner, Property 9: Configuration Persistence
    Validates: Requirements 4.1, 4.2, 4.3, 4.4, 4.5
    """
    
    @given(valid_config_data())
    def test_config_round_trip(self, config):
        """Property 9: Configuration Persistence - Round-trip consistency.
        
        For any valid configuration values (display name, audio settings, video
        settings, advance time), saving and then loading the configuration should
        produce equivalent values.
        
        Validates: Requirements 4.1, 4.2, 4.3, 4.4, 4.5
        """
        # Create a temporary config file for testing
        with tempfile.TemporaryDirectory() as tmpdir:
            config_path = Path(tmpdir) / "config.json"
            manager = ConfigManager(config_path=config_path)
            
            # Save the config
            manager.save_config(config)
            
            # Create a new manager instance to load from disk
            new_manager = ConfigManager(config_path=config_path)
            loaded_config = new_manager.load_config()
            
            # Verify all fields match
            assert loaded_config.display_name == config.display_name
            assert loaded_config.audio_muted == config.audio_muted
            assert loaded_config.video_enabled == config.video_enabled
            assert loaded_config.advance_join_minutes == config.advance_join_minutes
            assert loaded_config.auto_start == config.auto_start


class TestConfigManagerUnit:
    """Unit tests for ConfigManager.
    
    Tests specific examples and edge cases for configuration management.
    Requirements: 4.5
    """
    
    def test_load_existing_config_file(self):
        """Test loading an existing config file with valid data."""
        with tempfile.TemporaryDirectory() as tmpdir:
            config_path = Path(tmpdir) / "config.json"
            
            # Create a config file manually
            config_data = {
                "display_name": "Test User",
                "audio_muted": False,
                "video_enabled": True,
                "advance_join_minutes": 5,
                "auto_start": True
            }
            with open(config_path, 'w') as f:
                json.dump(config_data, f)
            
            # Load the config
            manager = ConfigManager(config_path=config_path)
            loaded_config = manager.load_config()
            
            # Verify all fields are loaded correctly
            assert loaded_config.display_name == "Test User"
            assert loaded_config.audio_muted is False
            assert loaded_config.video_enabled is True
            assert loaded_config.advance_join_minutes == 5
            assert loaded_config.auto_start is True
    
    def test_create_default_config_when_file_missing(self):
        """Test that default config is created when file doesn't exist."""
        with tempfile.TemporaryDirectory() as tmpdir:
            config_path = Path(tmpdir) / "config.json"
            
            # Ensure file doesn't exist
            assert not config_path.exists()
            
            # Load config (should create default)
            manager = ConfigManager(config_path=config_path)
            loaded_config = manager.load_config()
            
            # Verify default values
            assert loaded_config.display_name == "Zoom User"
            assert loaded_config.audio_muted is True
            assert loaded_config.video_enabled is False
            assert loaded_config.advance_join_minutes == 2
            assert loaded_config.auto_start is False
            
            # Verify file was created
            assert config_path.exists()
    
    def test_save_config_creates_valid_json(self):
        """Test that saving config creates a valid JSON file."""
        with tempfile.TemporaryDirectory() as tmpdir:
            config_path = Path(tmpdir) / "config.json"
            
            # Create and save a config
            manager = ConfigManager(config_path=config_path)
            config = Config(
                display_name="JSON Test",
                audio_muted=True,
                video_enabled=False,
                advance_join_minutes=3,
                auto_start=False
            )
            manager.save_config(config)
            
            # Verify file exists and contains valid JSON
            assert config_path.exists()
            
            with open(config_path, 'r') as f:
                data = json.load(f)  # This will raise if JSON is invalid
            
            # Verify JSON structure
            assert data["display_name"] == "JSON Test"
            assert data["audio_muted"] is True
            assert data["video_enabled"] is False
            assert data["advance_join_minutes"] == 3
            assert data["auto_start"] is False
    
    def test_handle_invalid_json_in_config_file(self):
        """Test handling of invalid JSON in config file."""
        with tempfile.TemporaryDirectory() as tmpdir:
            config_path = Path(tmpdir) / "config.json"
            
            # Create a file with invalid JSON
            with open(config_path, 'w') as f:
                f.write("{ invalid json content }")
            
            # Attempt to load config should raise JSONDecodeError
            manager = ConfigManager(config_path=config_path)
            with pytest.raises(json.JSONDecodeError):
                manager.load_config()
