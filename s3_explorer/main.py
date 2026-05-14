#!/usr/bin/env python3
"""
S3 Explorer CLI - Interactive S3 bucket file explorer and downloader

Usage:
    # Browse a bucket
    s3-explorer -k KEY -s SECRET -r ap-southeast-2 -b my-bucket

    # Save credentials as a profile for next time
    s3-explorer -k KEY -s SECRET -r ap-southeast-2 -b my-bucket --save-profile work

    # Load a saved profile
    s3-explorer --profile work

    # List saved profiles
    s3-explorer --list-profiles

    # Delete a saved profile
    s3-explorer --delete-profile work
"""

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
@click.option("--access-key",    "-k", envvar="AWS_ACCESS_KEY_ID",     help="AWS Access Key ID")
@click.option("--secret-key",    "-s", envvar="AWS_SECRET_ACCESS_KEY", help="AWS Secret Access Key")
@click.option("--region",        "-r", default="us-east-1", envvar="AWS_DEFAULT_REGION", help="AWS Region (default: us-east-1)")
@click.option("--bucket",        "-b", help="S3 Bucket name")
@click.option("--download-dir",  "-d", default=None, help="Download directory (default: ~/Downloads/s3-explorer)")
@click.option("--max-results",   "-m", default=50,   help="Maximum results shown (default: 50)")
@click.option("--ext",           "-e", default=None, help="Filter by extensions, e.g. pdf,xlsx")
@click.option("--profile",       "-p", default=None, help="Load credentials from a saved profile")
@click.option("--save-profile",        default=None, metavar="NAME", help="Save current credentials under NAME for future use")
@click.option("--list-profiles",       is_flag=True, help="List all saved profiles and exit")
@click.option("--delete-profile",      default=None, metavar="NAME", help="Delete a saved profile and exit")
@click.option("--quiet",         "-q", is_flag=True, help="Minimal output mode")
def main(access_key, secret_key, region, bucket, download_dir, max_results,
         ext, profile, save_profile, list_profiles, delete_profile, quiet):
    """S3 Explorer — Interactive CLI for browsing and downloading S3 files."""

    config = ConfigManager()
    ui = InteractiveUI(console, quiet=quiet)

    # ── Profile management commands (no bucket needed) ────────────────────────

    if list_profiles:
        profiles = config.list_profiles()
        if not profiles:
            console.print("[yellow]No saved profiles.[/yellow]")
            console.print("Save one with: [cyan]s3-explorer -k KEY -s SECRET -r REGION -b BUCKET --save-profile NAME[/cyan]")
        else:
            table = Table(title="Saved Profiles", show_header=True)
            table.add_column("Name", style="cyan")
            table.add_column("Region")
            table.add_column("Bucket")
            table.add_column("Access Key")
            for name in profiles:
                p = config.load_profile(name)
                table.add_row(
                    name,
                    p.get("region", "-"),
                    p.get("bucket", "-"),
                    (p.get("access_key") or "")[:8] + "…" if p.get("access_key") else "-",
                )
            console.print(table)
        sys.exit(0)

    if delete_profile:
        if config.delete_profile(delete_profile):
            console.print(f"[green]✓ Profile '{delete_profile}' deleted.[/green]")
        else:
            console.print(f"[red]✗ Profile '{delete_profile}' not found.[/red]")
        sys.exit(0)

    # ── Load from profile ─────────────────────────────────────────────────────

    if profile:
        profile_config = config.load_profile(profile)
        if not profile_config:
            ui.error(f"Profile '{profile}' not found.")
            console.print("Run [cyan]s3-explorer --list-profiles[/cyan] to see available profiles.")
            sys.exit(1)
        access_key = access_key or profile_config.get("access_key")
        secret_key = secret_key or profile_config.get("secret_key")
        region     = region     or profile_config.get("region")
        bucket     = bucket     or profile_config.get("bucket")

    # ── Prompt for missing credentials interactively ──────────────────────────

    if not access_key:
        access_key = ui.prompt("AWS Access Key ID")
    if not secret_key:
        secret_key = ui.prompt_secret("AWS Secret Access Key")
    if not bucket:
        bucket = ui.prompt("S3 Bucket Name")

    # ── Resolve defaults ──────────────────────────────────────────────────────

    if not download_dir:
        download_dir = config.get_default_download_dir()

    extensions = None
    if ext:
        extensions = [e.strip().lstrip(".").lower() for e in ext.split(",")]

    # ── Connect ───────────────────────────────────────────────────────────────

    ui.title("S3 Explorer")
    ui.info(f"Connecting to S3 bucket: {bucket} in {region}...")

    try:
        s3_client = S3Client(access_key, secret_key, region)
        s3_client.test_connection(bucket)
    except Exception as e:
        ui.error(f"Failed to connect to S3: {str(e)}")
        sys.exit(1)

    ui.success("Connected successfully!")

    # ── Save profile after successful connection ──────────────────────────────

    if save_profile:
        config.save_profile(save_profile, access_key, secret_key, region, bucket)
        ui.success(f"Profile '{save_profile}' saved. Load it next time with: --profile {save_profile}")

    # ── Launch TUI ────────────────────────────────────────────────────────────

    search_engine    = SearchEngine(s3_client, bucket)
    download_manager = DownloadManager(download_dir, console, quiet=quiet)

    ui.set_search_engine(search_engine)
    ui.set_extensions(extensions)
    ui.set_max_results(max_results)

    config.add_recent_bucket(bucket, access_key, secret_key, region)

    ui.run_interactive_loop(s3_client, bucket, download_manager)


if __name__ == "__main__":
    main()
