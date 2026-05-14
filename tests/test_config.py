"""Tests for ConfigManager — profiles, recent buckets, download dir."""

import json
import sys
import pytest
from pathlib import Path
from unittest.mock import patch

from s3_explorer.config import ConfigManager


@pytest.fixture
def config(tmp_path):
    """ConfigManager rooted in a temp directory."""
    mgr = ConfigManager.__new__(ConfigManager)
    mgr.config_dir = tmp_path / "s3-explorer"
    mgr.config_dir.mkdir()
    mgr.config_file = mgr.config_dir / "config.json"
    mgr.profiles_file = mgr.config_dir / "profiles.json"
    mgr.recent_file = mgr.config_dir / "recent.json"
    return mgr


class TestProfiles:
    def test_save_and_load(self, config):
        config.save_profile("work", "KEY", "SECRET", "us-east-1", "my-bucket")
        p = config.load_profile("work")
        assert p["access_key"] == "KEY"
        assert p["secret_key"] == "SECRET"
        assert p["region"] == "us-east-1"
        assert p["bucket"] == "my-bucket"

    def test_load_nonexistent_returns_none(self, config):
        assert config.load_profile("nonexistent") is None

    def test_list_profiles(self, config):
        config.save_profile("a", "k", "s", "r")
        config.save_profile("b", "k", "s", "r")
        assert set(config.list_profiles()) == {"a", "b"}

    def test_delete_profile(self, config):
        config.save_profile("temp", "k", "s", "r")
        assert config.delete_profile("temp") is True
        assert config.load_profile("temp") is None

    def test_delete_nonexistent_returns_false(self, config):
        assert config.delete_profile("ghost") is False


class TestRecentBuckets:
    def test_add_and_retrieve(self, config):
        config.add_recent_bucket("bucket-a", "k", "s", "r")
        recent = config.get_recent_buckets()
        assert "bucket-a" in recent

    def test_deduplication(self, config):
        config.add_recent_bucket("bucket-a", "k", "s", "r")
        config.add_recent_bucket("bucket-a", "k2", "s2", "r2")
        recent = config.get_recent_buckets()
        assert list(recent.keys()).count("bucket-a") == 1

    def test_limit_enforced(self, config):
        for i in range(10):
            config.add_recent_bucket(f"bucket-{i}", "k", "s", "r")
        recent = config.get_recent_buckets()
        assert len(recent) <= 5


class TestLoadJson:
    def test_returns_empty_dict_for_missing_file(self, config):
        assert config._load_json(config.config_dir / "missing.json") == {}

    def test_returns_empty_dict_for_corrupt_json(self, config, tmp_path):
        bad = config.config_dir / "bad.json"
        bad.write_text("{not valid json")
        assert config._load_json(bad) == {}


class TestDefaultDownloadDir:
    def test_linux_without_xdg(self, config):
        with patch.object(sys, "platform", "linux"):
            with patch("os.environ.get", return_value=None):
                d = config.get_default_download_dir()
        assert str(d).endswith("Downloads/s3-explorer")

    def test_linux_with_xdg(self, config, tmp_path):
        with patch.object(sys, "platform", "linux"):
            with patch("os.environ.get", return_value=str(tmp_path)):
                d = config.get_default_download_dir()
        assert str(d) == str(tmp_path / "s3-explorer")

    def test_windows(self, config):
        with patch.object(sys, "platform", "win32"):
            d = config.get_default_download_dir()
        assert str(d).endswith("Downloads/s3-explorer") or "Downloads" in str(d)

    def test_returns_path_object(self, config):
        d = config.get_default_download_dir()
        assert isinstance(d, Path)
