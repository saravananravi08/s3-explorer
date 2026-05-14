"""
Interactive TUI for S3 Explorer
Uses prompt_toolkit for advanced terminal input handling
"""

import os
import sys
import threading

from prompt_toolkit import Application
from prompt_toolkit.application import run_in_terminal
from prompt_toolkit.keys import Keys
from prompt_toolkit.layout import Layout, HSplit, Window, FormattedTextControl, ScrollablePane
from prompt_toolkit.key_binding import KeyBindings
from prompt_toolkit.filters import Filter as PTFilter
from prompt_toolkit.formatted_text import ANSI
from prompt_toolkit.styles import Style

from rich.console import Console


class DynamicFilter(PTFilter):
    """Filter that wraps a callable, evaluated at runtime."""
    def __init__(self, func):
        self.func = func

    def __call__(self):
        return self.func()


class InteractiveUI:
    """
    Interactive terminal UI with inline fuzzy filter and keyboard navigation.

    Pressing / enters filter mode — every character immediately filters the
    currently-listed files and folders without any extra S3 calls.
    Esc clears the filter and returns to the full listing.
    """

    def __init__(self, console=None, quiet=False):
        self.console = console or Console()
        self.quiet = quiet
        self.search_engine = None   # kept for future global search
        self.extensions = None
        self.max_results = 50

        # Directory state
        self.current_path = ""
        self.current_files = []
        self.current_folders = []

        # Filter state
        self.filter_buffer = ""     # live filter query
        self.filter_mode = False    # True while user is actively typing a filter

        # Selection / scroll
        self.selected_index = 0
        self.scroll_offset = 0

        self.status_message = ""

        # References set during run
        self._s3_client = None
        self._bucket = None
        self._download_manager = None

    # ── Public setters ────────────────────────────────────────────────────────

    def set_search_engine(self, engine):
        self.search_engine = engine

    def set_extensions(self, extensions):
        self.extensions = extensions

    def set_max_results(self, max_results):
        self.max_results = max_results

    # ── Simple I/O helpers ────────────────────────────────────────────────────

    def prompt(self, text, default=None):
        from prompt_toolkit import prompt as pt_prompt
        if default:
            return pt_prompt(f"{text} [{default}]: ", default=default)
        return pt_prompt(f"{text}: ")

    def prompt_secret(self, text):
        from prompt_toolkit import prompt as pt_prompt
        return pt_prompt(f"{text}: ", is_password=True)

    def title(self, text):
        if not self.quiet:
            self.console.print(f"\n[bold cyan]╔{'═' * 58}╗[/bold cyan]")
            self.console.print(f"[bold cyan]║  {text:<56}║[/bold cyan]")
            self.console.print(f"[bold cyan]╚{'═' * 58}╝[/bold cyan]\n")

    def info(self, text):
        if not self.quiet:
            self.console.print(f"[cyan]ℹ {text}[/cyan]")

    def success(self, text):
        if not self.quiet:
            self.console.print(f"[green]✓ {text}[/green]")

    def error(self, text):
        self.console.print(f"[red]✗ {text}[/red]")

    def warning(self, text):
        self.console.print(f"[yellow]⚠ {text}[/yellow]")

    # ── Internal helpers ──────────────────────────────────────────────────────

    def _format_date(self, dt):
        """Format a datetime (or None) as YYYY-MM-DD."""
        if dt is None:
            return "-"
        try:
            return dt.strftime("%Y-%m-%d")
        except Exception:
            return str(dt)[:10]

    def _format_size(self, size_bytes):
        if size_bytes == 0:
            return "0 B"
        for unit in ["B", "KB", "MB", "GB", "TB"]:
            if size_bytes < 1024:
                return f"{size_bytes:.1f} {unit}"
            size_bytes /= 1024
        return f"{size_bytes:.1f} PB"

    def _get_all_items(self):
        """Build the full unfiltered item list for the current directory."""
        items = []
        if self.current_path:
            items.append({"type": "parent", "name": ".."})
        for folder in sorted(self.current_folders):
            folder_name = folder.rstrip("/").split("/")[-1]
            items.append({"type": "folder", "path": folder, "name": folder_name})
        for file in sorted(self.current_files, key=lambda x: x.get("key", "")):
            file_name = file.get("key", "").split("/")[-1]
            items.append({
                "type": "file",
                "key": file.get("key", ""),
                "name": file_name,
                "size": file.get("size", 0),
                "last_modified": file.get("last_modified"),
            })
        return items

    def _get_filtered_items(self):
        """Return items filtered by the current filter_buffer (case-insensitive substring)."""
        items = self._get_all_items()
        if not self.filter_buffer:
            return items
        q = self.filter_buffer.lower()
        return [
            item for item in items
            if item["type"] == "parent" or q in item["name"].lower()
        ]

    def _get_item_at_index(self, idx):
        items = self._get_filtered_items()
        return items[idx] if 0 <= idx < len(items) else None

    def _get_total_items(self):
        return len(self._get_filtered_items())

    def _auto_scroll(self):
        visible_height = 15
        if self.selected_index >= self.scroll_offset + visible_height:
            self.scroll_offset = self.selected_index - visible_height + 1
        elif self.selected_index < self.scroll_offset:
            self.scroll_offset = self.selected_index
        self.scroll_offset = max(0, self.scroll_offset)

    # ── Rendering ─────────────────────────────────────────────────────────────

    def _render(self):
        """Single render function — directory view with optional inline filter bar."""
        items = self._get_filtered_items()
        all_items = self._get_all_items()
        lines = []

        lines.append("")
        lines.append(
            f"  \033[1;35m═══ S3 Explorer — s3://{self._bucket}/{self.current_path or ''} ═══\033[0m"
        )

        # ── Filter bar (shown while filtering) ───────────────────────────────
        if self.filter_buffer or self.filter_mode:
            cursor = "\033[36m▌\033[0m" if self.filter_mode else ""
            match_info = f"\033[90m({len(items)} of {len(all_items)} shown)\033[0m"
            lines.append(f"  \033[1;33m🔍  {self.filter_buffer}{cursor}\033[0m  {match_info}")
            lines.append(
                f"  \033[90m[Backspace] Edit  [Esc] Clear filter  [↑↓] Navigate  [Enter] Open  [d] Download\033[0m"
            )
        else:
            lines.append("")

        lines.append("")
        lines.append(f"  {'#':<4} {'Type':<6} {'Name':<42} {'Size':<10} {'Modified':<12}")
        lines.append(f"  {'─'*4} {'─'*6} {'─'*42} {'─'*10} {'─'*12}")
        lines.append("")

        if not items:
            if self.filter_buffer:
                lines.append(f"  \033[33mNo matches for '{self.filter_buffer}'\033[0m")
            else:
                lines.append("  \033[90mEmpty directory\033[0m")
        else:
            visible_height = 15
            # Clamp selection
            if self.selected_index >= len(items):
                self.selected_index = max(0, len(items) - 1)
            end_idx = min(len(items), self.scroll_offset + visible_height)

            for i in range(self.scroll_offset, end_idx):
                item = items[i]
                is_selected = i == self.selected_index
                prefix = "\033[1;36m❯\033[0m " if is_selected else "  "
                style = "\033[1;36m" if is_selected else ""
                reset = "\033[0m" if is_selected else ""

                if item["type"] == "parent":
                    icon, size_str, date_str = "📂", "-", "-"
                elif item["type"] == "folder":
                    icon, size_str, date_str = "📁", "-", "-"
                else:
                    icon = "📄"
                    size_str = self._format_size(item.get("size", 0))
                    date_str = self._format_date(item.get("last_modified"))

                # Highlight matched portion when filtering
                name = item["name"]
                if self.filter_buffer and item["type"] != "parent":
                    q = self.filter_buffer.lower()
                    lo = name.lower()
                    match_idx = lo.find(q)
                    if match_idx >= 0:
                        name = (
                            name[:match_idx]
                            + "\033[1;33m" + name[match_idx:match_idx + len(q)] + "\033[0m"
                            + (style if style else "")
                            + name[match_idx + len(q):]
                        )

                raw_name = item["name"]
                display_name = name[:40] + ".." if len(raw_name) > 42 else name
                lines.append(
                    f"  {prefix}{i+1:<3} {icon:<5} {style}{display_name:<42}{reset} {size_str:<10} \033[90m{date_str}\033[0m"
                )

        lines.append("")
        total = len(all_items)
        visible = len(items)
        scroll_info = f"items {self.scroll_offset+1}–{min(self.scroll_offset+15, visible)} of {visible}" if items else "no items"
        lines.append(
            f"\033[90m  Folders: {len(self.current_folders)} | Files: {len(self.current_files)}"
            + (f" | filtered {visible}/{total}" if self.filter_buffer else f" | {scroll_info}")
            + "\033[0m"
        )

        if not self.filter_mode and not self.filter_buffer:
            lines.append(
                f"\033[90m  [↑↓] Navigate  [Enter/o] Open  [d] Download  [/] Filter  [r] Refresh  [?] Help  [q] Quit\033[0m"
            )

        if self.status_message:
            lines.append(f"\033[91m  ⚠ {self.status_message}\033[0m")

        return "\n".join(lines)

    # ── Main loop ─────────────────────────────────────────────────────────────

    def run_interactive_loop(self, s3_client, bucket, download_manager):
        """Main interactive loop using prompt_toolkit."""
        self._s3_client = s3_client
        self._bucket = bucket
        self._download_manager = download_manager

        self._refresh_directory()

        kb = KeyBindings()

        def get_display_fragments():
            return ANSI(self._render())

        # ── Quit ──────────────────────────────────────────────────────────────

        @kb.add("c-c", eager=True)
        @kb.add("q", filter=DynamicFilter(lambda: not self.filter_mode))
        def quit_handler(event):
            event.app.exit(result="quit")

        # ── Filter mode — enter ───────────────────────────────────────────────

        @kb.add("/", filter=DynamicFilter(lambda: not self.filter_mode))
        def start_filter(event):
            """Press / to start typing a filter. Results narrow instantly."""
            self.filter_mode = True
            self.filter_buffer = ""
            self.selected_index = 0
            self.scroll_offset = 0

        # ── Filter mode — character input ─────────────────────────────────────

        @kb.add(Keys.Any, filter=DynamicFilter(lambda: self.filter_mode))
        def filter_type(event):
            char = event.data
            if char and char.isprintable() and char not in ("\n", "\r"):
                self.filter_buffer += char
                self.selected_index = 0
                self.scroll_offset = 0

        @kb.add("backspace", filter=DynamicFilter(lambda: self.filter_mode))
        def filter_backspace(event):
            if self.filter_buffer:
                self.filter_buffer = self.filter_buffer[:-1]
                self.selected_index = 0
                self.scroll_offset = 0
            else:
                # Backspace on empty filter exits filter mode
                self.filter_mode = False

        @kb.add("escape")
        def escape_handler(event):
            """Clear filter and exit filter mode."""
            self.filter_mode = False
            self.filter_buffer = ""
            self.selected_index = 0
            self.scroll_offset = 0
            self.status_message = ""

        # ── Navigation (works in both modes) ─────────────────────────────────

        @kb.add("up")
        def up_handler(event):
            if self.selected_index > 0:
                self.selected_index -= 1
                self._auto_scroll()

        @kb.add("down")
        def down_handler(event):
            if self.selected_index < self._get_total_items() - 1:
                self.selected_index += 1
                self._auto_scroll()

        @kb.add("pageup", filter=DynamicFilter(lambda: not self.filter_mode))
        def pageup_handler(event):
            self.selected_index = max(0, self.selected_index - 10)
            self._auto_scroll()

        @kb.add("pagedown", filter=DynamicFilter(lambda: not self.filter_mode))
        def pagedown_handler(event):
            self.selected_index = min(self._get_total_items() - 1, self.selected_index + 10)
            self._auto_scroll()

        @kb.add("home", filter=DynamicFilter(lambda: not self.filter_mode))
        def home_key_handler(event):
            self.selected_index = 0
            self.scroll_offset = 0

        @kb.add("end", filter=DynamicFilter(lambda: not self.filter_mode))
        def end_key_handler(event):
            self.selected_index = max(0, self._get_total_items() - 1)
            self._auto_scroll()

        # ── Open / download ───────────────────────────────────────────────────

        @kb.add("enter")
        async def enter_handler(event):
            item = self._get_item_at_index(self.selected_index)
            if not item:
                return
            if item["type"] in ("folder", "parent"):
                # Clear filter on navigation so new directory shows fully
                self.filter_mode = False
                self.filter_buffer = ""
                self._navigate_to(item)
            else:
                def do_download():
                    self._download_file(item["key"])
                    input("\nPress Enter to continue…")
                await run_in_terminal(do_download)

        @kb.add("o", filter=DynamicFilter(lambda: not self.filter_mode))
        @kb.add("l", filter=DynamicFilter(lambda: not self.filter_mode))
        async def open_handler(event):
            item = self._get_item_at_index(self.selected_index)
            if not item:
                return
            if item["type"] in ("folder", "parent"):
                self.filter_mode = False
                self.filter_buffer = ""
                self._navigate_to(item)
            else:
                def do_download():
                    self._download_file(item["key"])
                    input("\nPress Enter to continue…")
                await run_in_terminal(do_download)

        @kb.add("d", filter=DynamicFilter(lambda: not self.filter_mode))
        async def download_handler(event):
            item = self._get_item_at_index(self.selected_index)
            if item and item["type"] == "file":
                def do_download():
                    self._download_file(item["key"])
                    input("\nPress Enter to continue…")
                await run_in_terminal(do_download)

        # ── Misc ──────────────────────────────────────────────────────────────

        @kb.add("r", filter=DynamicFilter(lambda: not self.filter_mode))
        def refresh_handler(event):
            self._refresh_directory()

        @kb.add("h", filter=DynamicFilter(lambda: not self.filter_mode))
        def go_home_handler(event):
            self.current_path = ""
            self.selected_index = 0
            self.scroll_offset = 0
            self.filter_mode = False
            self.filter_buffer = ""
            self._refresh_directory()

        @kb.add("?", filter=DynamicFilter(lambda: not self.filter_mode))
        async def help_handler(event):
            def show_help():
                self._show_help()
                input("\nPress Enter to continue…")
            await run_in_terminal(show_help)

        # ── Build and run ─────────────────────────────────────────────────────

        text_control = FormattedTextControl(get_display_fragments)
        container = HSplit([
            ScrollablePane(content=Window(content=text_control, align="left")),
        ])
        layout = Layout(container)
        style = Style.from_dict({"": ""})

        app = Application(
            layout=layout,
            key_bindings=kb,
            style=style,
            full_screen=True,
        )

        return app.run()

    # ── Private helpers ───────────────────────────────────────────────────────

    def _navigate_to(self, item):
        self.status_message = ""
        if item["type"] == "parent":
            parts = [p for p in self.current_path.rstrip("/").split("/") if p]
            self.current_path = "/".join(parts[:-1]) + "/" if len(parts) > 1 else ""
        else:
            self.current_path = item["path"]
        self.selected_index = 0
        self.scroll_offset = 0
        self._refresh_directory()

    def _refresh_directory(self):
        self.status_message = ""
        if self._s3_client and self._bucket:
            try:
                folders, files = self._s3_client.list_objects(self._bucket, self.current_path)
                self.current_folders = [
                    f if isinstance(f, str) else f.get("key", "") for f in folders
                ]
                self.current_files = (
                    files
                    if files and isinstance(files[0], dict)
                    else [{"key": f, "size": 0} for f in files]
                )
            except Exception as e:
                self.status_message = f"Error listing directory: {e}"

    def _download_file(self, key):
        filename = key.split("/")[-1]
        self.console.print(f"\n[cyan]Downloading:[/cyan] {filename}")
        try:
            result = self._download_manager.download_file(
                self._s3_client, self._bucket, key
            )
            if result:
                self.success(f"Saved to: {result}")
            else:
                self.error("Download failed")
        except Exception as e:
            self.error(f"Error: {e}")

    def _show_help(self):
        self.console.print("""
╔══════════════════════════════════════════════════════════╗
║                  S3 Explorer — Help                      ║
╠══════════════════════════════════════════════════════════╣
║                                                          ║
║  Navigation                                              ║
║  ↑ / ↓        Move selection up/down                    ║
║  PgUp/PgDn   Jump 10 items                              ║
║  Home/End    Jump to first/last item                    ║
║  Enter / o   Open folder or download file               ║
║  h           Go to bucket root                          ║
║                                                          ║
║  Inline Filter  (like browser Ctrl+F)                   ║
║  /           Start typing to filter current listing     ║
║  Backspace   Edit filter (empty → exit filter mode)     ║
║  ↑ / ↓        Navigate filtered results                 ║
║  Enter       Open folder / download file from filter    ║
║  Esc         Clear filter and show all items            ║
║                                                          ║
║  Actions                                                 ║
║  d           Download selected file                     ║
║  r           Refresh current directory                  ║
║  ?           Show this help                             ║
║                                                          ║
║  Quit                                                    ║
║  q / Ctrl+C  Quit S3 Explorer                          ║
║                                                          ║
╚══════════════════════════════════════════════════════════╝""")
