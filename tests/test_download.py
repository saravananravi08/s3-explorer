"""Tests for DownloadManager."""

import os
import pytest
from pathlib import Path
from unittest.mock import MagicMock, patch, call

from s3_explorer.download import DownloadManager


@pytest.fixture
def download_dir(tmp_path):
    return tmp_path / "downloads"


@pytest.fixture
def manager(download_dir):
    from rich.console import Console
    return DownloadManager(download_dir, Console(quiet=True), quiet=True)


@pytest.fixture
def mock_s3():
    client = MagicMock()
    client.get_object_metadata.return_value = {"ContentLength": 1024}
    return client


class TestInit:
    def test_creates_download_dir(self, download_dir):
        from rich.console import Console
        DownloadManager(download_dir, Console(quiet=True))
        assert download_dir.exists()


class TestGenerateFilename:
    def test_simple_filename(self, manager, download_dir):
        dest = manager._generate_filename("folder/report.pdf")
        assert dest == download_dir / "report.pdf"

    def test_duplicate_gets_timestamp(self, manager, download_dir):
        (download_dir / "report.pdf").touch()
        dest = manager._generate_filename("folder/report.pdf")
        assert dest.name != "report.pdf"
        assert dest.suffix == ".pdf"
        assert "report_" in dest.name

    def test_no_path_prefix(self, manager, download_dir):
        dest = manager._generate_filename("file.txt")
        assert dest == download_dir / "file.txt"


class TestDownloadFile:
    def test_successful_download(self, manager, mock_s3, download_dir):
        result = manager.download_file(mock_s3, "bucket", "path/file.txt")
        mock_s3.client.download_file.assert_called_once()
        assert result is not None
        assert "file.txt" in result

    def test_download_uses_correct_key(self, manager, mock_s3):
        manager.download_file(mock_s3, "my-bucket", "deep/nested/doc.pdf")
        args = mock_s3.client.download_file.call_args
        assert args[0][0] == "my-bucket"
        assert args[0][1] == "deep/nested/doc.pdf"

    def test_returns_none_on_failure(self, manager, mock_s3):
        mock_s3.client.download_file.side_effect = Exception("network error")
        result = manager.download_file(mock_s3, "bucket", "file.txt")
        assert result is None

    def test_custom_destination(self, manager, mock_s3, tmp_path):
        custom = tmp_path / "custom.txt"
        result = manager.download_file(mock_s3, "bucket", "file.txt", destination=custom)
        assert result == str(custom)


class TestFormatSize:
    @pytest.mark.parametrize("size,expected", [
        (0, "0 B"),
        (500, "500.0 B"),
        (1024, "1.0 KB"),
        (1024 * 1024, "1.0 MB"),
        (1024 ** 3, "1.0 GB"),
    ])
    def test_human_readable(self, size, expected):
        assert DownloadManager._format_size(size) == expected


class TestListDownloads:
    def test_returns_files(self, manager, download_dir):
        (download_dir / "a.txt").touch()
        (download_dir / "b.pdf").touch()
        files = manager.list_downloads()
        names = {f.name for f in files}
        assert "a.txt" in names
        assert "b.pdf" in names

    def test_empty_dir(self, manager):
        assert manager.list_downloads() == []
