"""
Interactive TUI for S3 Explorer
Uses prompt_toolkit for advanced terminal input handling
"""

import os
import sys
import time

from prompt_toolkit import Application
from prompt_toolkit.buffer import Buffer
from prompt_toolkit.layout import Layout, HSplit, Window, FormattedTextControl
from prompt_toolkit.styles import Style
from prompt_toolkit.widgets import TextArea
from prompt_toolkit.key_binding import KeyBindings

from rich.console import Console
from rich.table import Table


class InteractiveUI:
    """
    Interactive terminal UI with search and keyboard navigation
    Uses prompt_toolkit for advanced input handling
    """

    def __init__(self, console=None, quiet=False):
        self.console = console or Console()
        self.quiet = quiet
        self.search_engine = None
        self.extensions = None
        self.max_results = 50

        # State
        self.current_path = ""
        self.current_files = []
        self.current_folders = []
        self.selected_index = 0
        self.search_results = []
        self.is_searching = False
        self.search_buffer = ""
        self.search_start_time = 0

        # References (set during run)
        self._s3_client = None
        self._bucket = None
        self._download_manager = None

        # Debounce settings
        self.debounce_delay = 0.3  # 300ms

    def set_search_engine(self, engine):
        self.search_engine = engine

    def set_extensions(self, extensions):
        self.extensions = extensions

    def set_max_results(self, max_results):
        self.max_results = max_results

    def title(self, text):
        if not self.quiet:
            self.console.print(f"\n[bold cyan]╔{'═' * 58}╗[/bold cyan]")
            self.console.print(f"[bold cyan]║{' ' * 15}{text}{' ' * 31}║[/bold cyan]")
            self.console.print(f"[bold cyan]╚{'═' * 58}╝[/bold cyan]\n")

    def info(self, text):
        if not self.quiet:
            self.console.print(f"[cyan]ℹ {text}[/cyan]")

    def success(self, text):
        if not self.quiet:
            self.console.print(f"[green]✓ {text}[/green]")

    def error(self, text):
        self.console.print(f"[red]✗ {text}[/red]", err=True)

    def warning(self, text):
        self.console.print(f"[yellow]⚠ {text}[/yellow]")

    def clear_screen(self):
        if os.name == "nt":
            os.system("cls")
        else:
            os.system("clear")

    def _format_size(self, size_bytes):
        """Format bytes to human readable"""
        if size_bytes == 0:
            return "0 B"
        for unit in ["B", "KB", "MB", "GB", "TB"]:
            if size_bytes < 1024:
                return f"{size_bytes:.1f} {unit}"
            size_bytes /= 1024
        return f"{size_bytes:.1f} PB"

    def _get_item_at_index(self, idx):
        """Get the item at the given index"""
        items = []

        # Parent directory
        if self.current_path:
            items.append({"type": "parent", "path": self.current_path, "name": ".."})

        # Folders
        for folder in sorted(self.current_folders):
            folder_name = folder.rstrip("/").split("/")[-1]
            items.append({"type": "folder", "path": folder, "name": folder_name})

        # Files
        for file in sorted(self.current_files, key=lambda x: x.get("key", "")):
            file_name = file.get("key", "").split("/")[-1]
            items.append({"type": "file", "key": file.get("key", ""), "name": file_name, "size": file.get("size", 0)})

        if 0 <= idx < len(items):
            return items[idx]
        return None

    def _get_total_items(self):
        """Get total number of items in current view"""
        return len(self.current_folders) + len(self.current_files) + (1 if self.current_path else 0)

    def _render_directory_view(self):
        """Render current directory as formatted text"""
        lines = []

        # Header
        lines.append("")
        lines.append(f"  \033[1;35m═══ S3 Explorer - s3://{self._bucket}/{self.current_path or ''} ═══\033[0m")
        lines.append("")

        items = []
        if self.current_path:
            items.append({"type": "parent", "name": ".."})
        for folder in sorted(self.current_folders):
            folder_name = folder.rstrip("/").split("/")[-1]
            items.append({"type": "folder", "name": folder_name, "path": folder})
        for file in sorted(self.current_files, key=lambda x: x.get("key", "")):
            file_name = file.get("key", "").split("/")[-1]
            items.append({"type": "file", "name": file_name, "key": file.get("key", ""), "size": file.get("size", 0)})

        # Column headers
        lines.append(f"  {'No':<4} {'Type':<6} {'Name':<50} {'Size':<12}")
        lines.append(f"  {'--':<4} {'----':<6} {'----':<50} {'----':<12}")
        lines.append("")

        for i, item in enumerate(items):
            is_selected = i == self.selected_index
            prefix = "\033[1;36m❯\033[0m " if is_selected else "  "
            style = "\033[1;36m" if is_selected else ""

            if item["type"] == "parent":
                icon = "📂"
                size_str = "-"
            elif item["type"] == "folder":
                icon = "📁"
                size_str = "-"
            else:
                icon = "📄"
                size_str = self._format_size(item.get("size", 0))

            name = item["name"][:48] + ".." if len(item["name"]) > 50 else item["name"]

            reset = "\033[0m" if is_selected else ""
            lines.append(f"  {prefix}{i+1:<3} {icon:<5} {style}{name:<50}{reset} {size_str:<12}")

        lines.append("")
        lines.append(f"\033[90m  Folders: {len(self.current_folders)} | Files: {len(self.current_files)} | Press / to search, ? for help\033[0m")

        return "\n".join(lines)

    def _render_search_view(self):
        """Render search results"""
        lines = []

        # Header
        lines.append("")
        lines.append(f"  \033[1;35m═══ Search: {self.search_buffer} ═══\033[0m")
        lines.append("")

        if not self.search_buffer:
            lines.append("  \033[90mType to search... (↑↓ navigate, Enter select, Esc cancel)\033[0m")
        elif not self.search_results:
            lines.append(f"  \033[90mNo results for '{self.search_buffer}'\033[0m")
        else:
            lines.append(f"  \033[36mFound {len(self.search_results)} results\033[0m")
            lines.append(f"  \033[90m(↑↓ navigate, Enter select, Esc cancel)\033[0m")
            lines.append("")

            for i, result in enumerate(self.search_results[:20]):
                is_selected = i == self.selected_index
                prefix = "\033[1;36m❯\033[0m " if is_selected else "  "
                style = "\033[1;36m" if is_selected else ""

                key = result.get("key", "")
                is_folder = key.endswith("/")
                icon = "📁" if is_folder else "📄"
                size_str = self._format_size(result.get("size", 0)) if not is_folder else "-"

                # Show path
                path_parts = key.rstrip("/").split("/")
                filename = path_parts[-1][:28]
                if len(path_parts) > 1:
                    folder_path = "/".join(path_parts[:-1])[:18]
                    display_name = f"\033[90m{folder_path}/\033[0m"
                else:
                    display_name = ""

                name = f"{display_name}{filename}"
                name = name[:45]

                reset = "\033[0m" if is_selected else ""
                lines.append(f"  {prefix}{i+1:<3} {icon:<5} {style}{name:<45}{reset} {size_str:<8}")

        return "\n".join(lines)

    def run_interactive_loop(self, s3_client, bucket, download_manager):
        """Main interactive loop using prompt_toolkit"""
        self._s3_client = s3_client
        self._bucket = bucket
        self._download_manager = download_manager

        # Load initial data
        self._refresh_directory()

        # Create key bindings
        kb = KeyBindings()

        # Mode flag
        search_mode = [False]

        def get_display_text():
            if search_mode[0]:
                return self._render_search_view()
            else:
                return self._render_directory_view()

        @kb.add("c-c", eager=True)
        @kb.add("q")
        def quit_handler(event):
            event.app.exit(result="quit")

        @kb.add("/")
        def search_handler(event):
            search_mode[0] = True
            self.is_searching = True
            self.search_buffer = ""
            self.search_results = []
            self.selected_index = 0

        @kb.add("escape")
        def escape_handler(event):
            if search_mode[0]:
                search_mode[0] = False
                self.is_searching = False
                self.search_buffer = ""

        @kb.add("up", filter=lambda: not search_mode[0])
        def up_handler(event):
            if self.selected_index > 0:
                self.selected_index -= 1

        @kb.add("down", filter=lambda: not search_mode[0])
        def down_handler(event):
            total = self._get_total_items()
            if self.selected_index < total - 1:
                self.selected_index += 1

        @kb.add("enter", filter=lambda: not search_mode[0])
        def enter_handler(event):
            item = self._get_item_at_index(self.selected_index)
            if item:
                if item["type"] == "folder" or item["type"] == "parent":
                    self._navigate_to(item)
                else:
                    self._handle_file(item)

        @kb.add("r")
        def refresh_handler(event):
            self._refresh_directory()

        @kb.add("o", filter=lambda: not search_mode[0])
        @kb.add("l", filter=lambda: not search_mode[0])
        def open_handler(event):
            item = self._get_item_at_index(self.selected_index)
            if item:
                if item["type"] == "folder" or item["type"] == "parent":
                    self._navigate_to(item)
                else:
                    self._handle_file(item)

        @kb.add("d", filter=lambda: not search_mode[0])
        def download_handler(event):
            item = self._get_item_at_index(self.selected_index)
            if item and item["type"] == "file":
                self._download_file(item["key"])

        @kb.add("h")
        def home_handler(event):
            self.current_path = ""
            self.selected_index = 0
            self._refresh_directory()

        @kb.add("?")
        def help_handler(event):
            self._show_help()

        @kb.add("any", eager=True, filter=lambda: search_mode[0])
        def char_handler(event):
            """Handle character input in search mode"""
            if hasattr(event, 'key') and event.key:
                return
            # Get character from key
            try:
                char = event.char
                if char:
                    self.search_buffer += char
                    self.search_start_time = time.time()
                    self.selected_index = 0
            except:
                pass

        # Create the text display
        text_control = FormattedTextControl(
            lambda: [('', get_display_text())]
        )

        container = HSplit([
            Window(content=text_control, align="left"),
        ])

        layout = Layout(container)

        # Style
        style = Style.from_dict({
            "": "",
        })

        # Create application
        app = Application(
            layout=layout,
            key_bindings=kb,
            style=style,
            full_screen=True,
        )

        # Run the app
        result = app.run()

        return result

    def _execute_search(self):
        """Execute the search with debounce"""
        if self.search_buffer and self.search_engine:
            try:
                self.search_results = self.search_engine.fuzzy_search(
                    self.search_buffer,
                    max_results=self.max_results,
                    extensions=self.extensions
                )
            except Exception as e:
                self.error(f"Search error: {e}")
                self.search_results = []

    def _navigate_to(self, item):
        """Navigate to a folder or parent directory"""
        if item["type"] == "parent":
            parts = self.current_path.rstrip("/").split("/")
            if len(parts) > 1 and parts[0]:
                self.current_path = "/".join(parts[:-1]) + "/"
            elif len(parts) > 1:
                self.current_path = "/".join(parts[:-2]) + "/" if len(parts) > 2 else ""
            else:
                self.current_path = ""
        else:
            self.current_path = item["path"]

        self.selected_index = 0
        self._refresh_directory()

    def _handle_file(self, item):
        """Handle file selection"""
        self._download_file(item["key"])

    def _refresh_directory(self):
        """Refresh current directory listing"""
        if self._s3_client and self._bucket:
            folders, files = self._s3_client.list_objects(self._bucket, self.current_path)
            self.current_folders = [f if isinstance(f, str) else f.get("key", "") for f in folders]
            self.current_files = files if files and isinstance(files[0], dict) else [{"key": f, "size": 0} for f in files]

    def _download_file(self, key):
        """Download a file"""
        filename = key.split("/")[-1]
        self.console.print(f"\n[cyan]Downloading:[/cyan] {filename}")

        try:
            result = self._download_manager.download_file(self._s3_client, self._bucket, key)
            if result:
                self.success(f"Saved to: {result}")
            else:
                self.error("Download failed")
        except Exception as e:
            self.error(f"Error: {e}")

    def _show_help(self):
        """Show help dialog"""
        help_text = """
╔══════════════════════════════════════════════════════════╗
║                    S3 Explorer - Help                    ║
╠══════════════════════════════════════════════════════════╣
║                                                          ║
║  Navigation                                              ║
║  ─────────────────────────────────────────────────────   ║
║  ↑ / ↓      Navigate through files and folders           ║
║  Enter      Open folder / Download file                  ║
║  o / l      Open selected item                           ║
║  h          Go to bucket root (home)                     ║
║  ..         Go to parent directory                       ║
║                                                          ║
║  Search                                                    ║
║  ─────────────────────────────────────────────────────   ║
║  /         Open search mode                              ║
║  Esc       Cancel search                                 ║
║  Enter     Select search result                          ║
║                                                          ║
║  Actions                                                  ║
║  ─────────────────────────────────────────────────────   ║
║  d         Download selected file                        ║
║  r         Refresh current directory                     ║
║  ?         Show this help                                ║
║                                                          ║
║  Quit                                                     ║
║  ─────────────────────────────────────────────────────   ║
║  q         Quit S3 Explorer                              ║
║  Ctrl+C    Force quit                                    ║
║                                                          ║
╚══════════════════════════════════════════════════════════╝
        """
        self.console.print(help_text)