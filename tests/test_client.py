"""Tests for S3Client wrapper."""

import pytest
from unittest.mock import MagicMock, patch, call
from botocore.exceptions import ClientError

from s3_explorer.client import S3Client


@pytest.fixture
def mock_boto3_client():
    with patch("boto3.client") as mock:
        yield mock


@pytest.fixture
def s3_client(mock_boto3_client):
    client = S3Client("AKIATEST", "secret", "ap-southeast-2")
    client.client = MagicMock()
    return client


class TestS3ClientInit:
    def test_creates_boto3_client(self, mock_boto3_client):
        S3Client("KEY", "SECRET", "us-east-1")
        mock_boto3_client.assert_called_once_with(
            "s3",
            aws_access_key_id="KEY",
            aws_secret_access_key="SECRET",
            region_name="us-east-1",
        )


class TestTestConnection:
    def test_calls_head_bucket(self, s3_client):
        s3_client.test_connection("my-bucket")
        s3_client.client.head_bucket.assert_called_once_with(Bucket="my-bucket")

    def test_raises_on_missing_bucket(self, s3_client):
        s3_client.client.head_bucket.side_effect = ClientError(
            {"Error": {"Code": "NoSuchBucket", "Message": ""}}, "HeadBucket"
        )
        with pytest.raises(ClientError):
            s3_client.test_connection("nonexistent")


class TestListObjects:
    def _make_paginator(self, pages):
        paginator = MagicMock()
        paginator.paginate.return_value = pages
        return paginator

    def test_returns_folders_and_files(self, s3_client):
        page = {
            "CommonPrefixes": [{"Prefix": "folder1/"}, {"Prefix": "folder2/"}],
            "Contents": [
                {"Key": "file1.txt", "Size": 100},
                {"Key": "file2.pdf", "Size": 200},
            ],
        }
        s3_client.client.get_paginator.return_value = self._make_paginator([page])

        folders, files = s3_client.list_objects("bucket", "")
        assert folders == ["folder1/", "folder2/"]
        assert len(files) == 2
        assert files[0]["key"] == "file1.txt"
        assert files[0]["size"] == 100

    def test_skips_prefix_itself(self, s3_client):
        """Objects whose key equals the prefix (folder markers) are excluded."""
        page = {
            "Contents": [
                {"Key": "sub/", "Size": 0},
                {"Key": "sub/file.txt", "Size": 50},
            ],
        }
        s3_client.client.get_paginator.return_value = self._make_paginator([page])

        _, files = s3_client.list_objects("bucket", "sub/")
        keys = [f["key"] for f in files]
        assert "sub/" not in keys
        assert "sub/file.txt" in keys

    def test_empty_bucket(self, s3_client):
        s3_client.client.get_paginator.return_value = self._make_paginator([{}])
        folders, files = s3_client.list_objects("bucket", "")
        assert folders == []
        assert files == []

    def test_pagination_merges_pages(self, s3_client):
        pages = [
            {"Contents": [{"Key": f"file{i}.txt", "Size": i} for i in range(5)]},
            {"Contents": [{"Key": f"file{i}.txt", "Size": i} for i in range(5, 10)]},
        ]
        s3_client.client.get_paginator.return_value = self._make_paginator(pages)
        _, files = s3_client.list_objects("bucket", "")
        assert len(files) == 10


class TestDownloadObject:
    def test_calls_download_file(self, s3_client):
        s3_client.download_object("bucket", "key/file.txt", "/tmp/file.txt")
        s3_client.client.download_file.assert_called_once_with(
            "bucket", "key/file.txt", "/tmp/file.txt"
        )


class TestListAllKeys:
    def test_yields_all_keys(self, s3_client):
        page = {"Contents": [{"Key": "a.txt"}, {"Key": "b.txt"}]}
        s3_client.client.get_paginator.return_value.paginate.return_value = [page]
        keys = list(s3_client.list_all_keys("bucket"))
        assert keys == ["a.txt", "b.txt"]
