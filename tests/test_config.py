"""
Tests for the configuration loading system.
"""
import os
import pytest
import tempfile
import shutil

from core.config import (
    load_config,
    load_notifications_config,
    load_settings_config,
    ConfigCache,
    substitute_env_vars,
    clear_cache,
)


class TestSubstituteEnvVars:
    """Test environment variable substitution functionality."""

    def test_simple_substitution(self):
        """Test basic ${VAR} substitution."""
        os.environ["TEST_VAR"] = "hello"
        result = substitute_env_vars("Value is ${TEST_VAR}")
        assert result == "Value is hello"

    def test_default_value_when_not_set(self):
        """Test ${VAR:-default} uses default when var not set."""
        os.environ.pop("UNSET_VAR", None)
        result = substitute_env_vars("Value is ${UNSET_VAR:-default_value}")
        assert result == "Value is default_value"

    def test_default_value_when_set(self):
        """Test ${VAR:-default} uses actual value when var is set."""
        os.environ["SET_VAR"] = "actual_value"
        result = substitute_env_vars("Value is ${SET_VAR:-default_value}")
        assert result == "Value is actual_value"

    def test_multiple_substitutions(self):
        """Test multiple env vars in same string."""
        os.environ["VAR1"] = "first"
        os.environ["VAR2"] = "second"
        result = substitute_env_vars("${VAR1} and ${VAR2}")
        assert result == "first and second"

    def test_no_substitution_needed(self):
        """Test string without env vars passes through unchanged."""
        result = substitute_env_vars("Plain text without variables")
        assert result == "Plain text without variables"


class TestConfigCache:
    """Test configuration caching functionality."""

    def setup_method(self):
        """Set up test fixtures."""
        self.cache = ConfigCache()

    def test_cache_store_and_retrieve(self):
        """Test storing and retrieving config from cache."""
        config = {"key": "value"}
        self.cache.store("test_config", config)
        assert self.cache.get("test_config") == config

    def test_cache_miss_returns_none(self):
        """Test that cache miss returns None."""
        assert self.cache.get("nonexistent") is None

    def test_cache_has_key(self):
        """Test cache has_key method."""
        self.cache.store("existing", {"data": True})
        assert self.cache.has_key("existing") is True
        assert self.cache.has_key("missing") is False

    def test_cache_clear(self):
        """Test clearing the cache."""
        self.cache.store("key1", {"data": 1})
        self.cache.store("key2", {"data": 2})
        self.cache.clear()
        assert self.cache.has_key("key1") is False


class TestLoadConfig:
    """Test generic config loading functionality."""

    def setup_method(self):
        """Set up temporary directory for test config files."""
        clear_cache()
        self.temp_dir = tempfile.mkdtemp()

    def teardown_method(self):
        """Clean up temporary directory."""
        shutil.rmtree(self.temp_dir)

    def test_load_simple_yaml(self):
        """Test loading a simple YAML config."""
        config_content = """
database:
  host: localhost
  port: 5432
"""
        config_path = self._write_test_config(config_content)
        result = load_config(config_path)
        assert result["database"]["host"] == "localhost"
        assert result["database"]["port"] == 5432

    def test_load_yaml_with_env_substitution(self):
        """Test loading YAML with environment variable substitution."""
        os.environ["DB_HOST"] = "db.example.com"
        config_content = """
database:
  host: ${DB_HOST}
  port: 5432
"""
        config_path = self._write_test_config(config_content)
        result = load_config(config_path)
        assert result["database"]["host"] == "db.example.com"

    def test_load_yaml_with_default_value(self):
        """Test loading YAML with default value substitution."""
        os.environ.pop("OPTIONAL_VALUE", None)
        config_content = """
settings:
  value: ${OPTIONAL_VALUE:-default123}
"""
        config_path = self._write_test_config(config_content)
        result = load_config(config_path)
        assert result["settings"]["value"] == "default123"

    def test_load_missing_file_returns_empty_dict(self):
        """Test that missing config file returns empty dict."""
        result = load_config("/nonexistent/path/config.yaml")
        assert result == {}

    def _write_test_config(self, content: str) -> str:
        """Helper to write test config file."""
        path = os.path.join(self.temp_dir, "test_config.yaml")
        with open(path, "w") as f:
            f.write(content)
        return path


class TestNotificationConfig:
    """Test notification configuration loading."""

    def setup_method(self):
        """Set up temporary directory for test config files."""
        clear_cache()
        self.temp_dir = tempfile.mkdtemp()

    def teardown_method(self):
        """Clean up temporary directory."""
        shutil.rmtree(self.temp_dir)

    def test_load_full_notification_config(self):
        """Test loading complete notification configuration."""
        config_content = """
webhook:
  enabled: true
  url: https://example.com/webhook
telegram:
  enabled: false
rate_limiting:
  enabled: true
"""
        config_path = self._write_test_config(config_content)
        result = load_notifications_config(config_path)

        assert result.webhook["enabled"] is True
        assert result.telegram["enabled"] is False
        assert result.rate_limiting["enabled"] is True

    def test_load_notification_with_env_vars(self):
        """Test notification config with environment variable substitution."""
        os.environ["WEBHOOK_URL"] = "https://custom.webhook.com"

        config_content = """
webhook:
  url: ${WEBHOOK_URL}
"""
        config_path = self._write_test_config(config_content)
        result = load_notifications_config(config_path)

        assert result.webhook["url"] == "https://custom.webhook.com"

    def _write_test_config(self, content: str) -> str:
        """Helper to write test config file."""
        path = os.path.join(self.temp_dir, "notifications.yaml")
        with open(path, "w") as f:
            f.write(content)
        return path


class TestSettingsConfig:
    """Test main settings configuration loading."""

    def setup_method(self):
        """Set up temporary directory for test config files."""
        clear_cache()
        self.temp_dir = tempfile.mkdtemp()

    def teardown_method(self):
        """Clean up temporary directory."""
        shutil.rmtree(self.temp_dir)

    def test_load_full_settings_config(self):
        """Test loading complete settings configuration."""
        config_content = """
target_container:
  name: openclaw-agent
economy:
  initial_grant: 100.0
evolution:
  days: 7
polling:
  main_interval: 60
"""
        config_path = self._write_test_config(config_content)
        result = load_settings_config(config_path)

        assert result.target_container["name"] == "openclaw-agent"
        assert result.economy["initial_grant"] == 100.0
        assert result.evolution["days"] == 7

    def test_load_settings_with_env_vars(self):
        """Test settings config with environment variable substitution."""
        os.environ["CONTAINER_NAME"] = "my-custom-agent"

        config_content = """
target_container:
  name: ${CONTAINER_NAME}
"""
        config_path = self._write_test_config(config_content)
        result = load_settings_config(config_path)

        assert result.target_container["name"] == "my-custom-agent"

    def _write_test_config(self, content: str) -> str:
        """Helper to write test config file."""
        path = os.path.join(self.temp_dir, "settings.yaml")
        with open(path, "w") as f:
            f.write(content)
        return path
