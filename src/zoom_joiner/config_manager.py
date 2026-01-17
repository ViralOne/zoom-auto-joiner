"""Configuration management for the Zoom Meeting Auto-Joiner."""

import json
import os
from pathlib import Path
from typing import Optional

from .models import Config


class ConfigManager:
    """Manages configuration persistence and retrieval.
    
    Handles loading, saving, and accessing configuration settings
    stored in ~/.zoom-joiner/config.json.
    """
    
    DEFAULT_CONFIG_DIR = Path.home() / ".zoom-joiner"
    DEFAULT_CONFIG_FILE = DEFAULT_CONFIG_DIR / "config.json"
    
    def __init__(self, config_path: Optional[Path] = None):
        """Initialize the ConfigManager.
        
        Args:
            config_path: Optional custom path to config file.
                        Defaults to ~/.zoom-joiner/config.json
        """
        self.config_path = config_path or self.DEFAULT_CONFIG_FILE
        self._config: Optional[Config] = None
    
    def load_config(self) -> Config:
        """Load configuration from file.
        
        If the config file doesn't exist, creates it with default values.
        
        Returns:
            Config object with loaded or default settings
            
        Raises:
            ValueError: If config file contains invalid data
            json.JSONDecodeError: If config file contains invalid JSON
        """
        if not self.config_path.exists():
            # Create default config if file doesn't exist
            default_config = Config(
                display_name="Zoom User",
                audio_muted=True,
                video_enabled=False,
                advance_join_minutes=2,
                auto_start=False
            )
            self.save_config(default_config)
            self._config = default_config
            return default_config
        
        try:
            with open(self.config_path, 'r') as f:
                data = json.load(f)
            
            # Create Config object from loaded data
            self._config = Config(
                display_name=data.get("display_name", "Zoom User"),
                audio_muted=data.get("audio_muted", True),
                video_enabled=data.get("video_enabled", False),
                advance_join_minutes=data.get("advance_join_minutes", 2),
                auto_start=data.get("auto_start", False),
                join_method=data.get("join_method", "auto")
            )
            return self._config
            
        except json.JSONDecodeError as e:
            raise json.JSONDecodeError(
                f"Invalid JSON in config file: {self.config_path}",
                e.doc,
                e.pos
            )
        except (KeyError, TypeError, ValueError) as e:
            raise ValueError(f"Invalid config data: {e}")
    
    def save_config(self, config: Config) -> None:
        """Save configuration to file.
        
        Creates the config directory if it doesn't exist.
        Writes JSON with proper formatting (indentation).
        
        Args:
            config: Config object to save
            
        Raises:
            OSError: If unable to create directory or write file
        """
        # Ensure config directory exists
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Convert Config to dictionary
        config_dict = {
            "display_name": config.display_name,
            "audio_muted": config.audio_muted,
            "video_enabled": config.video_enabled,
            "advance_join_minutes": config.advance_join_minutes,
            "auto_start": config.auto_start,
            "join_method": config.join_method
        }
        
        # Write to file with proper formatting
        with open(self.config_path, 'w') as f:
            json.dump(config_dict, f, indent=2)
        
        self._config = config
    
    def get_display_name(self) -> str:
        """Get the configured display name.
        
        Returns:
            Display name string
        """
        if self._config is None:
            self._config = self.load_config()
        return self._config.display_name
    
    def set_display_name(self, name: str) -> None:
        """Set the display name.
        
        Args:
            name: New display name
            
        Raises:
            ValueError: If name is empty
        """
        if self._config is None:
            self._config = self.load_config()
        
        # Create new config with updated name
        updated_config = Config(
            display_name=name,
            audio_muted=self._config.audio_muted,
            video_enabled=self._config.video_enabled,
            advance_join_minutes=self._config.advance_join_minutes,
            auto_start=self._config.auto_start,
            join_method=self._config.join_method
        )
        self.save_config(updated_config)
    
    def get_audio_default(self) -> bool:
        """Get the default audio muted setting.
        
        Returns:
            True if audio should be muted by default, False otherwise
        """
        if self._config is None:
            self._config = self.load_config()
        return self._config.audio_muted
    
    def set_audio_default(self, muted: bool) -> None:
        """Set the default audio muted setting.
        
        Args:
            muted: True to mute audio by default, False otherwise
        """
        if self._config is None:
            self._config = self.load_config()
        
        updated_config = Config(
            display_name=self._config.display_name,
            audio_muted=muted,
            video_enabled=self._config.video_enabled,
            advance_join_minutes=self._config.advance_join_minutes,
            auto_start=self._config.auto_start,
            join_method=self._config.join_method
        )
        self.save_config(updated_config)
    
    def get_video_default(self) -> bool:
        """Get the default video enabled setting.
        
        Returns:
            True if video should be enabled by default, False otherwise
        """
        if self._config is None:
            self._config = self.load_config()
        return self._config.video_enabled
    
    def set_video_default(self, enabled: bool) -> None:
        """Set the default video enabled setting.
        
        Args:
            enabled: True to enable video by default, False otherwise
        """
        if self._config is None:
            self._config = self.load_config()
        
        updated_config = Config(
            display_name=self._config.display_name,
            audio_muted=self._config.audio_muted,
            video_enabled=enabled,
            advance_join_minutes=self._config.advance_join_minutes,
            auto_start=self._config.auto_start,
            join_method=self._config.join_method
        )
        self.save_config(updated_config)
    
    def get_advance_join_minutes(self) -> int:
        """Get the advance join time in minutes.
        
        Returns:
            Number of minutes before meeting start to join
        """
        if self._config is None:
            self._config = self.load_config()
        return self._config.advance_join_minutes
    
    def set_advance_join_minutes(self, minutes: int) -> None:
        """Set the advance join time in minutes.
        
        Args:
            minutes: Number of minutes before meeting start to join
            
        Raises:
            ValueError: If minutes is negative
            TypeError: If minutes is not an integer
        """
        if self._config is None:
            self._config = self.load_config()
        
        updated_config = Config(
            display_name=self._config.display_name,
            audio_muted=self._config.audio_muted,
            video_enabled=self._config.video_enabled,
            advance_join_minutes=minutes,
            auto_start=self._config.auto_start,
            join_method=self._config.join_method
        )
        self.save_config(updated_config)
    
    def get_auto_start(self) -> bool:
        """Get the auto-start setting.
        
        Returns:
            True if service should start on boot, False otherwise
        """
        if self._config is None:
            self._config = self.load_config()
        return self._config.auto_start
    
    def set_auto_start(self, enabled: bool) -> None:
        """Set the auto-start setting.
        
        Args:
            enabled: True to start service on boot, False otherwise
        """
        if self._config is None:
            self._config = self.load_config()
        
        updated_config = Config(
            display_name=self._config.display_name,
            audio_muted=self._config.audio_muted,
            video_enabled=self._config.video_enabled,
            advance_join_minutes=self._config.advance_join_minutes,
            auto_start=enabled,
            join_method=self._config.join_method
        )
        self.save_config(updated_config)
    
    def get_join_method(self) -> str:
        """Get the preferred join method.
        
        Returns:
            Join method: 'auto', 'app', or 'browser'
        """
        if self._config is None:
            self._config = self.load_config()
        return self._config.join_method
    
    def set_join_method(self, method: str) -> None:
        """Set the preferred join method.
        
        Args:
            method: Join method - 'auto', 'app', or 'browser'
            
        Raises:
            ValueError: If method is not valid
        """
        if self._config is None:
            self._config = self.load_config()
        
        updated_config = Config(
            display_name=self._config.display_name,
            audio_muted=self._config.audio_muted,
            video_enabled=self._config.video_enabled,
            advance_join_minutes=self._config.advance_join_minutes,
            auto_start=self._config.auto_start,
            join_method=method
        )
        self.save_config(updated_config)
