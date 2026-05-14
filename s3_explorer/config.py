"""
Configuration manager for S3 Explorer
Handles profiles, recent buckets, and default settings
"""

import os
import sys
import json
from pathlib import Path


class ConfigManager:
    """Manages configuration, profiles, and recent buckets"""

    def __init__(self):
        self.config_dir = Path.home() / ".config" / "s3-explorer"
        self.config_dir.mkdir(parents=True, exist_ok=True)
        self.config_file = self.config_dir / "config.json"
        self.profiles_file = self.config_dir / "profiles.json"
        self.recent_file = self.config_dir / "recent.json"

    def _load_json(self, filepath):
        """Load JSON file, return empty dict if doesn't exist"""
        if filepath.exists():
            try:
                with open(filepath, "r") as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError):
                return {}
        return {}

    def _save_json(self, filepath, data):
        """Save data to JSON file"""
        with open(filepath, "w") as f:
            json.dump(data, f, indent=2)

    def get_default_download_dir(self):
        """Get default download directory"""
        home = Path.home()
        # sys.platform is 'darwin' on macOS, 'win32' on Windows, 'linux' on Linux
        # os.name returns 'posix' on both Linux and macOS, so it cannot distinguish them
        if sys.platform == "win32":
            return home / "Downloads" / "s3-explorer"
        xdg_download = os.environ.get("XDG_DOWNLOAD_DIR")
        if xdg_download:
            return Path(xdg_download) / "s3-explorer"
        return home / "Downloads" / "s3-explorer"

    def save_profile(self, name, access_key, secret_key, region, bucket=None):
        """Save a named profile"""
        profiles = self._load_json(self.profiles_file)
        profiles[name] = {
            "access_key": access_key,
            "secret_key": secret_key,
            "region": region,
            "bucket": bucket
        }
        self._save_json(self.profiles_file, profiles)
        return True

    def load_profile(self, name):
        """Load a named profile"""
        profiles = self._load_json(self.profiles_file)
        return profiles.get(name)

    def list_profiles(self):
        """List all saved profiles"""
        profiles = self._load_json(self.profiles_file)
        return list(profiles.keys())

    def delete_profile(self, name):
        """Delete a profile"""
        profiles = self._load_json(self.profiles_file)
        if name in profiles:
            del profiles[name]
            self._save_json(self.profiles_file, profiles)
            return True
        return False

    def add_recent_bucket(self, bucket, access_key, secret_key, region, limit=5):
        """Add bucket to recent list"""
        recent = self._load_json(self.recent_file)

        # Remove if already exists
        recent = {k: v for k, v in recent.items() if k != bucket}

        # Add to front
        recent[bucket] = {
            "access_key": access_key,
            "secret_key": secret_key,
            "region": region
        }

        # Keep only last N entries
        keys = list(recent.keys())
        if len(keys) > limit:
            for k in keys[limit:]:
                del recent[k]

        self._save_json(self.recent_file, recent)

    def get_recent_buckets(self):
        """Get list of recent buckets"""
        return self._load_json(self.recent_file)

    def get_default_config(self):
        """Get default configuration"""
        return self._load_json(self.config_file)