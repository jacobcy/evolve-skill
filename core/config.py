"""
Configuration loading system for OpenClaw Evolution.

Provides YAML configuration loading with environment variable substitution,
caching, and typed configuration objects.

Usage:
    from core.config import load_settings_config, load_notifications_config

    settings = load_settings_config("./config/settings.yaml")
    notifications = load_notifications_config("./config/notifications.yaml")
"""

import os
import re
from dataclasses import dataclass, field
from typing import Any, Optional

import yaml


# Regex pattern for environment variable substitution
# Matches ${VAR_NAME} or ${VAR_NAME:-default_value}
ENV_VAR_PATTERN = re.compile(r'\$\{([A-Za-z_][A-Za-z0-9_]*)(?::-([^}]*))?\}')


@dataclass
class NotificationConfig:
    """Typed configuration for notification settings."""
    webhook: dict = field(default_factory=dict)
    telegram: dict = field(default_factory=dict)
    email: dict = field(default_factory=dict)
    slack: dict = field(default_factory=dict)
    rate_limiting: dict = field(default_factory=dict)
    event_routing: dict = field(default_factory=dict)


@dataclass
class SettingsConfig:
    """Typed configuration for main settings."""
    target_container: dict = field(default_factory=dict)
    economy: dict = field(default_factory=dict)
    evolution: dict = field(default_factory=dict)
    polling: dict = field(default_factory=dict)


class ConfigCache:
    """
    Simple in-memory cache for loaded configurations.

    Prevents repeated file I/O and YAML parsing for frequently accessed configs.
    """

    def __init__(self) -> None:
        self._cache: dict = {}

    def get(self, key: str) -> Optional[dict]:
        """Retrieve a config from cache by key."""
        return self._cache.get(key)

    def store(self, key: str, value: dict) -> None:
        """Store a config in cache."""
        self._cache[key] = value

    def has_key(self, key: str) -> bool:
        """Check if a key exists in cache."""
        return key in self._cache

    def clear(self) -> None:
        """Clear all cached configs."""
        self._cache.clear()


# Global cache instance
_config_cache = ConfigCache()


def substitute_env_vars(value: str) -> str:
    """
    Substitute environment variables in a string.

    Supports two formats:
    - ${VAR_NAME} - substitutes with env var value, empty if not set
    - ${VAR_NAME:-default} - substitutes with env var value or default if not set

    Args:
        value: String potentially containing ${VAR} patterns

    Returns:
        String with environment variables substituted
    """
    if not isinstance(value, str):
        return value

    def replace_match(match: re.Match) -> str:
        var_name = match.group(1)
        default_value = match.group(2)

        env_value = os.environ.get(var_name)

        if env_value is not None:
            return env_value
        elif default_value is not None:
            return default_value
        else:
            return ""

    return ENV_VAR_PATTERN.sub(replace_match, value)


def _process_yaml_value(value: Any) -> Any:
    """
    Recursively process YAML values to substitute environment variables.

    Handles strings, lists, and dicts.
    """
    if isinstance(value, str):
        return substitute_env_vars(value)
    elif isinstance(value, list):
        return [_process_yaml_value(item) for item in value]
    elif isinstance(value, dict):
        return {
            _process_yaml_value(k): _process_yaml_value(v)
            for k, v in value.items()
        }
    else:
        return value


def load_config(config_path: str) -> dict:
    """
    Load a YAML configuration file with environment variable substitution.

    Uses caching to avoid repeated file I/O. Missing files return empty dict.

    Args:
        config_path: Path to the YAML configuration file

    Returns:
        Parsed configuration as dictionary, or empty dict if file missing
    """
    # Check cache first
    cached = _config_cache.get(config_path)
    if cached is not None:
        return cached

    # Handle missing files gracefully
    if not os.path.exists(config_path):
        return {}

    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # First substitute environment variables in raw content
        substituted_content = substitute_env_vars(content)

        # Then parse YAML
        config = yaml.safe_load(substituted_content)

        # Handle empty files
        if config is None:
            config = {}

        # Process any nested structures for env vars
        config = _process_yaml_value(config)

        # Cache the result
        _config_cache.store(config_path, config)

        return config

    except yaml.YAMLError as e:
        raise yaml.YAMLError(f"Failed to parse config at {config_path}: {e}")
    except Exception as e:
        raise IOError(f"Failed to read config at {config_path}: {e}")


def load_notifications_config(config_path: str) -> NotificationConfig:
    """
    Load notification configuration with typed result.

    Args:
        config_path: Path to notifications YAML file

    Returns:
        NotificationConfig dataclass with loaded settings
    """
    config = load_config(config_path)

    return NotificationConfig(
        webhook=config.get("webhook", {}),
        telegram=config.get("telegram", {}),
        email=config.get("email", {}),
        slack=config.get("slack", {}),
        rate_limiting=config.get("rate_limiting", {}),
        event_routing=config.get("event_routing", {}),
    )


def load_settings_config(config_path: str) -> SettingsConfig:
    """
    Load main settings configuration with typed result.

    Args:
        config_path: Path to settings YAML file

    Returns:
        SettingsConfig dataclass with loaded settings
    """
    config = load_config(config_path)

    return SettingsConfig(
        target_container=config.get("target_container", {}),
        economy=config.get("economy", {}),
        evolution=config.get("evolution", {}),
        polling=config.get("polling", {}),
    )


def clear_cache() -> None:
    """Clear the configuration cache."""
    _config_cache.clear()


def get_cache() -> ConfigCache:
    """Get the global config cache instance."""
    return _config_cache
