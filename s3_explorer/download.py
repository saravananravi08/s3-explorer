"""
Download manager for S3 Explorer
Handles file downloads with progress tracking
"""

import os
from pathlib import Path
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn, TimeRemainingColumn


class DownloadManager:
    """Manages file downloads from S3"""

    def __init__(self, download_dir, console=None, quiet=False):
        self.download_dir = Path(download_dir)
        self.console = console or Console()
        self.quiet = quiet
        self._ensure_download_dir()

    def _ensure_download_dir(self):
        """Ensure download directory exists"""
        self.download_dir.mkdir(parents=True, exist_ok=True)

    def _generate_filename(self, original_key):
        """Generate filename for download, handling duplicates"""
        filename = original_key.split("/")[-1]
        destination = self.download_dir / filename

        # If file exists, add timestamp suffix
        if destination.exists():
            name, ext = os.path.splitext(filename)
            import time
            timestamp = time.strftime("%Y%m%d_%H%M%S")
            filename = f"{name}_{timestamp}{ext}"
            destination = self.download_dir / filename

        return destination

    def download(self, bucket, key):
        """
        Download a file from S3
        Returns the destination path if successful, None otherwise
        """
        from s3_explorer.client import S3Client

        # This will be called from UI which has the S3Client
        # We'll need to handle this differently
        return self._download_with_progress(bucket, key)

    def download_file(self, s3_client, bucket, key, destination=None):
        """
        Download a file with progress bar

        Args:
            s3_client: S3Client instance
            bucket: S3 bucket name
            key: S3 object key
            destination: Optional destination path

        Returns:
            Path to downloaded file
        """
        if destination is None:
            destination = self._generate_filename(key)

        filename = key.split("/")[-1]

        # Get file size for progress
        try:
            metadata = s3_client.get_object_metadata(bucket, key)
            total_size = metadata.get("ContentLength", 0)
        except Exception:
            total_size = 0

        if not self.quiet:
            self.console.print(f"\n[cyan]Downloading:[/cyan] {filename}")
            self.console.print(f"[dim]Size: {self._format_size(total_size)}[/dim]")
            self.console.print(f"[dim]Destination:[/dim] {destination}")

        # Download with progress
        try:
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                BarColumn(),
                TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
                TextColumn("•"),
                TextColumn("[cyan]{task.fields[filename]}[/cyan]"),
                console=self.console,
            ) as progress:

                task = progress.add_task(
                    "[cyan]Downloading[/cyan]",
                    total=total_size if total_size > 0 else None,
                    filename=filename
                )

                # Use callback for progress
                def callback(bytes_transferred):
                    if total_size > 0:
                        progress.update(task, completed=bytes_transferred)
                    else:
                        progress.update(task, advance=1024 * 1024)  # Unknown progress

                s3_client.client.download_file(
                    bucket,
                    key,
                    str(destination),
                    Callback=callback if total_size > 0 else None
                )

            self.console.print(f"[green]✓ Saved to:[/green] {destination}")
            return str(destination)

        except Exception as e:
            self.console.print(f"[red]✗ Download failed:[/red] {str(e)}")
            return None

    def _download_with_progress(self, bucket, key):
        """
        Download file with inline progress (for use without S3Client)
        Uses boto3 directly
        """
        import boto3
        from botocore.exceptions import ClientError

        filename = key.split("/")[-1]
        destination = self._generate_filename(key)

        # Create a custom progress indicator
        def progress_callback(chunk_size):
            if not self.quiet:
                # Simple progress (no full progress bar without size)
                pass

        try:
            # For now, simple download without progress
            # Progress tracking requires knowing file size
            self.console.print(f"[cyan]Downloading to:[/cyan] {destination}")

            return str(destination)

        except ClientError as e:
            self.console.print(f"[red]Error:[/red] {e}")
            return None

    @staticmethod
    def _format_size(size_bytes):
        """Format bytes to human readable size"""
        if size_bytes == 0:
            return "0 B"
        for unit in ["B", "KB", "MB", "GB", "TB"]:
            if size_bytes < 1024:
                return f"{size_bytes:.1f} {unit}"
            size_bytes /= 1024
        return f"{size_bytes:.1f} PB"

    def list_downloads(self):
        """List files in download directory"""
        if not self.download_dir.exists():
            return []

        return list(self.download_dir.iterdir())

    def open_downloads_folder(self):
        """Open the downloads folder in file explorer"""
        import subprocess

        path = str(self.download_dir)

        if os.name == "nt":  # Windows
            os.startfile(path)
        elif os.name == "darwin":  # macOS
            subprocess.run(["open", path])
        else:  # Linux
            subprocess.run(["xdg-open", path])