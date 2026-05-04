"""Configuration management for the Zoom Meeting Auto-Joiner."""

import json
from dataclasses import replace
from pathlib import Path
from typing import Optional

from .models import Config


class ConfigManager:
    """Manages configuration persistence and retrieval."""

    DEFAULT_CONFIG_DIR = Path.home() / ".zoom-joiner"
    DEFAULT_CONFIG_FILE = DEFAULT_CONFIG_DIR / "config.json"

    def __init__(self, config_path: Optional[Path] = None):
        self.config_path = config_path or self.DEFAULT_CONFIG_FILE
        self._config: Optional[Config] = None

    def load_config(self) -> Config:
        """Load configuration from file, creating defaults if missing."""
        if not self.config_path.exists():
            default_config = Config(display_name="Zoom User")
            self.save_config(default_config)
            self._config = default_config
            return default_config

        try:
            with open(self.config_path, 'r') as f:
                data = json.load(f)
            self._config = Config.from_dict(data)
            return self._config
        except json.JSONDecodeError as e:
            raise json.JSONDecodeError(
                f"Invalid JSON in config file: {self.config_path}", e.doc, e.pos
            )
        except (KeyError, TypeError, ValueError) as e:
            raise ValueError(f"Invalid config data: {e}")

    def save_config(self, config: Config) -> None:
        """Save configuration to file."""
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.config_path, 'w') as f:
            json.dump(config.to_dict(), f, indent=2)
        self._config = config

    def _ensure_loaded(self) -> Config:
        if self._config is None:
            self._config = self.load_config()
        return self._config

    def _update(self, **kwargs) -> None:
        """Replace config fields and persist."""
        self._config = replace(self._ensure_loaded(), **kwargs)
        self.save_config(self._config)

    # --- getters ---
    def get_display_name(self) -> str:
        return self._ensure_loaded().display_name

    def get_audio_default(self) -> bool:
        return self._ensure_loaded().audio_muted

    def get_video_default(self) -> bool:
        return self._ensure_loaded().video_enabled

    def get_advance_join_minutes(self) -> int:
        return self._ensure_loaded().advance_join_minutes

    def get_auto_start(self) -> bool:
        return self._ensure_loaded().auto_start

    def get_join_method(self) -> str:
        return self._ensure_loaded().join_method

    # --- setters ---
    def set_display_name(self, name: str) -> None:
        self._update(display_name=name)

    def set_audio_default(self, muted: bool) -> None:
        self._update(audio_muted=muted)

    def set_video_default(self, enabled: bool) -> None:
        self._update(video_enabled=enabled)

    def set_advance_join_minutes(self, minutes: int) -> None:
        self._update(advance_join_minutes=minutes)

    def set_auto_start(self, enabled: bool) -> None:
        self._update(auto_start=enabled)

    def set_join_method(self, method: str) -> None:
        self._update(join_method=method)
