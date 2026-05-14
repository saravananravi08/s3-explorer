#!/usr/bin/env python3
"""
S3 Explorer CLI - Interactive S3 bucket file explorer and downloader

Usage:
    s3-explorer --access-key KEY --secret-key SECRET --region REGION --bucket BUCKET

    Or with environment variables:
    export AWS_ACCESS_KEY_ID=xxx
    export AWS_SECRET_ACCESS_KEY=xxx
    export AWS_DEFAULT_REGION=xxx
    s3-explorer --bucket BUCKET

    Or load from saved config:
    s3-explorer --profile my-config --bucket BUCKET
"""

import os
import sys
import click
from rich.console import Console
from rich.table import Table

from s3_explorer.config import ConfigManager
from s3_explorer.client import S3Client
from s3_explorer.search import SearchEngine
from s3_explorer.ui import InteractiveUI
from s3_explorer.download import DownloadManager

console = Console()


@click.command()
@click.option(
    "--access-key", "-k",
    envvar="AWS_ACCESS_KEY_ID",
    help="AWS Access Key ID"
)
@click.option(
    "--secret-key", "-s",
    envvar="AWS_SECRET_ACCESS_KEY",
    help="AWS Secret Access Key"
)
@click.option(
    "--region", "-r",
    default="us-east-1",
    envvar="AWS_DEFAULT_REGION",
    help="AWS Region (default: us-east-1)"
)
@click.option(
    "--bucket", "-b",
    help="S3 Bucket name (required)"
)
@click.option(
    "--download-dir", "-d",
    default=None,
    help="Download directory (default: ~/Downloads/s3-explorer)"
)
@click.option(
    "--max-results", "-m",
    default=50,
    help="Maximum search results to show (default: 50)"
)
@click.option(
    "--ext", "-e",
    default=None,
    help="Filter by file extensions (comma-separated, e.g., pdf,xlsx)"
)
@click.option(
    "--profile", "-p",
    default=None,
    help="Load credentials from saved profile"
)
@click.option(
    "--quiet", "-q",
    is_flag=True,
    help="Minimal output mode"
)
def main(access_key, secret_key, region, bucket, download_dir, max_results, ext, profile, quiet):
    """
    S3 Explorer - Interactive CLI for browsing and downloading S3 files
    """
    config = ConfigManager()
    ui = InteractiveUI(console, quiet=quiet)

    # Load from profile if specified
    if profile:
        profile_config = config.load_profile(profile)
        if profile_config:
            access_key = access_key or profile_config.get("access_key")
            secret_key = secret_key or profile_config.get("secret_key")
            region = region or profile_config.get("region")
            bucket = bucket or profile_config.get("bucket")
        else:
            ui.error(f"Profile '{profile}' not found. Use --save-profile to create one.")
            sys.exit(1)

    # Request credentials interactively if not provided
    if not access_key:
        access_key = ui.prompt("AWS Access Key ID")
    if not secret_key:
        secret_key = ui.prompt_secret("AWS Secret Access Key")
    if not bucket:
        bucket = ui.prompt("S3 Bucket Name")

    # Set default download directory
    if not download_dir:
        download_dir = config.get_default_download_dir()

    # Parse extensions filter
    extensions = None
    if ext:
        extensions = [e.strip().lstrip(".").lower() for e in ext.split(",")]

    # Connect to S3
    ui.title("S3 Explorer")
    ui.info(f"Connecting to S3 bucket: {bucket} in {region}...")

    try:
        s3_client = S3Client(access_key, secret_key, region)
        # Test connection
        s3_client.list_buckets()
    except Exception as e:
        ui.error(f"Failed to connect to S3: {str(e)}")
        sys.exit(1)

    ui.success("Connected successfully!")

    # Initialize components
    search_engine = SearchEngine(s3_client, bucket)
    download_manager = DownloadManager(download_dir, console, quiet=quiet)

    # Create interactive UI
    ui.set_search_engine(search_engine)
    ui.set_extensions(extensions)
    ui.set_max_results(max_results)

    # Save to recent buckets
    config.add_recent_bucket(bucket, access_key, secret_key, region)

    # Start interactive session
    ui.run_interactive_loop(s3_client, bucket, download_manager)


if __name__ == "__main__":
    main()