"""
S3 Explorer - Interactive CLI for S3 bucket exploration and file downloads
"""

__version__ = "1.0.0"
__author__ = "S3 Explorer Team"

from s3_explorer.client import S3Client
from s3_explorer.config import ConfigManager
from s3_explorer.search import SearchEngine
from s3_explorer.download import DownloadManager

__all__ = [
    "S3Client",
    "ConfigManager",
    "SearchEngine",
    "DownloadManager",
]