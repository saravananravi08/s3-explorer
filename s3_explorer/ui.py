"""
Interactive TUI for S3 Explorer
Uses prompt_toolkit for advanced terminal input handling
"""

import os
import sys
import time
import threading

from prompt_toolkit import Application
from prompt_toolkit.application import run_in_terminal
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
    Interactive terminal UI with search and keyboard navigation.
    Uses prompt_toolkit for full-screen rendering and key handling.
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
        self.scroll_offset = 0
        self.search_results = []
        self.is_searching = False
        self.search_buffer = ""
        self.status_message = ""

        # References (set during run)
        self._s3_client = None
        self._bucket = None
        self._download_manager = None

        self.debounce_delay = 0.3

    def set_search_engine(self, engine):
        self.search_engine = engine

    def set_extensions(self, extensions):
        self.extensions = extensions

    def set_max_results(self, max_results):
        self.max_results = max_results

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

    def clear_screen(self):
        os.system("cls" if os.name == "nt" else "clear")

    def _format_size(self, size_bytes):
        if size_bytes == 0:
            return "0 B"
        for unit in ["B", "KB", "MB", "GB", "TB"]:
            if size_bytes < 1024:
                return f"{size_bytes:.1f} {unit}"
            size_bytes /= 1024
        return f"{size_bytes:.1f} PB"

    def _get_item_at_index(self, idx):
        items = []
        if self.current_path:
            items.append({"type": "parent", "path": self.current_path, "name": ".."})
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
            })
        if 0 <= idx < len(items):
            return items[idx]
        return None

    def _get_total_items(self):
        return len(self.current_folders) + len(self.current_files) + (1 if self.current_path else 0)

    def _auto_scroll(self):
        visible_height = 15
        if self.selected_index >= self.scroll_offset + visible_height:
            self.scroll_offset = self.selected_index - visible_height + 1
        elif self.selected_index < self.scroll_offset:
            self.scroll_offset = self.selected_index
        self.scroll_offset = max(0, self.scroll_offset)

    def _render_directory_view(self):
        lines = []
        lines.append("")
        lines.append(f"  \033[1;35m═══ S3 Explorer — s3://{self._bucket}/{self.current_path or ''} ═══\033[0m")
        lines.append("")

        items = []
        if self.current_path:
            items.append({"type": "parent", "name": ".."})
        for folder in sorted(self.current_folders):
            folder_name = folder.rstrip("/").split("/")[-1]
            items.append({"type": "folder", "name": folder_name, "path": folder})
        for file in sorted(self.current_files, key=lambda x: x.get("key", "")):
            file_name = file.get("key", "").split("/")[-1]
            items.append({
                "type": "file",
                "name": file_name,
                "key": file.get("key", ""),
                "size": file.get("size", 0),
            })

        lines.append(f"  {'#':<4} {'Type':<6} {'Name':<50} {'Size':<12}")
        lines.append(f"  {'─'*4} {'─'*6} {'─'*50} {'─'*12}")
        lines.append("")

        visible_height = 15
        end_idx = min(len(items), self.scroll_offset + visible_height)
        for i in range(self.scroll_offset, end_idx):
            item = items[i]
            is_selected = i == self.selected_index
            prefix = "\033[1;36m❯\033[0m " if is_selected else "  "
            style = "\033[1;36m" if is_selected else ""
            reset = "\033[0m" if is_selected else ""

            if item["type"] == "parent":
                icon, size_str = "📂", "-"
            elif item["type"] == "folder":
                icon, size_str = "📁", "-"
            else:
                icon = "📄"
                size_str = self._format_size(item.get("size", 0))

            name = item["name"][:48] + ".." if len(item["name"]) > 50 else item["name"]
            lines.append(f"  {prefix}{i+1:<3} {icon:<5} {style}{name:<50}{reset} {size_str:<12}")

        lines.append("")
        scroll_info = f"items {self.scroll_offset+1}–{end_idx} of {len(items)}" if items else "Empty directory"
        lines.append(f"\033[90m  Folders: {len(self.current_folders)} | Files: {len(self.current_files)} | {scroll_info}\033[0m")
        lines.append(f"\033[90m  [↑↓] Navigate  [Enter/o] Open  [d] Download  [/] Search  [r] Refresh  [?] Help  [q] Quit\033[0m")
        if getattr(self, "_cache_loading", False):
            lines.append(f"\033[90m  ⏳ Indexing bucket for search…\033[0m")

        if self.status_message:
            lines.append(f"\033[91m  ⚠ {self.status_message}\033[0m")

        return "\n".join(lines)

    def _render_search_view(self):
        lines = []
        lines.append("")
        lines.append(f"  \033[1;35m═══ Search results: \"{self.search_buffer}\" ═══\033[0m")
        lines.append("")

        if not self.search_buffer:
            lines.append("  \033[90mPress / to open search prompt\033[0m")
        elif not self.search_results:
            lines.append(f"  \033[33mNo results for '{self.search_buffer}'\033[0m")
        else:
            lines.append(f"  \033[36mFound {len(self.search_results)} results\033[0m")
            lines.append(f"  \033[90m[↑↓] Navigate  [Enter] Go to file  [d] Download  [Esc] Back to directory\033[0m")
            lines.append("")

            visible_height = 15
            end_idx = min(len(self.search_results), self.scroll_offset + visible_height)
            for i in range(self.scroll_offset, end_idx):
                result = self.search_results[i]
                is_selected = i == self.selected_index
                prefix = "\033[1;36m❯\033[0m " if is_selected else "  "
                style = "\033[1;36m" if is_selected else ""
                reset = "\033[0m" if is_selected else ""

                key = result.get("key", "")
                is_folder = key.endswith("/")
                icon = "📁" if is_folder else "📄"
                size_str = self._format_size(result.get("size", 0)) if not is_folder else "-"

                path_parts = key.rstrip("/").split("/")
                filename = path_parts[-1]
                if len(path_parts) > 1:
                    folder_path = "/".join(path_parts[:-1])
                    if len(folder_path) > 20:
                        folder_path = "…" + folder_path[-19:]
                    display_name = f"\033[90m{folder_path}/\033[0m{filename}"
                else:
                    display_name = filename

                score = result.get("score", 0)
                lines.append(
                    f"  {prefix}{i+1:<3} {icon:<5} {style}{display_name:<55}{reset} {size_str:<8} \033[90m{score}%\033[0m"
                )

        if self.status_message:
            lines.append(f"\033[91m  ⚠ {self.status_message}\033[0m")

        return "\n".join(lines)

    def run_interactive_loop(self, s3_client, bucket, download_manager):
        """Main interactive loop using prompt_toolkit."""
        self._s3_client = s3_client
        self._bucket = bucket
        self._download_manager = download_manager

        self._refresh_directory()

        # Pre-load the search index in the background so the first search is instant.
        self._cache_loading = False
        if self.search_engine:
            self._cache_loading = True
            def _preload():
                try:
                    self.search_engine._ensure_cache()
                finally:
                    self._cache_loading = False
            threading.Thread(target=_preload, daemon=True).start()

        kb = KeyBindings()
        search_mode = [False]

        def get_display_fragments():
            text = self._render_search_view() if search_mode[0] else self._render_directory_view()
            return ANSI(text)

        # ── Quit ──────────────────────────────────────────────────────────────

        @kb.add("c-c", eager=True)
        @kb.add("q")
        def quit_handler(event):
            event.app.exit(result="quit")

        # ── Search ────────────────────────────────────────────────────────────

        @kb.add("/")
        async def search_handler(event):
            """Pause TUI, prompt for query in terminal, then show results."""
            def get_search():
                sys.stdout.write("\n\033[1;35mSearch (fuzzy): \033[0m")
                sys.stdout.flush()
                try:
                    search_input = input()
                except (EOFError, KeyboardInterrupt):
                    return
                if not search_input.strip():
                    return
                # If background indexing is still running, wait for it
                if getattr(self, "_cache_loading", False):
                    sys.stdout.write("\033[90mWaiting for index to finish…\033[0m")
                    sys.stdout.flush()
                    while getattr(self, "_cache_loading", False):
                        time.sleep(0.05)
                    sys.stdout.write("\r\033[K")  # clear the waiting line
                    sys.stdout.flush()
                self.search_buffer = search_input.strip()
                self._execute_search()
                if self.search_results:
                    search_mode[0] = True
                    self.is_searching = True
                    self.selected_index = 0
                    self.scroll_offset = 0
                else:
                    sys.stdout.write(f"\033[33mNo results for \"{self.search_buffer}\"\033[0m\n")
                    sys.stdout.flush()
                    time.sleep(0.8)

            await run_in_terminal(get_search)

        @kb.add("escape")
        def escape_handler(event):
            if search_mode[0]:
                search_mode[0] = False
                self.is_searching = False
                self.search_buffer = ""
                self.selected_index = 0
                self.scroll_offset = 0

        # ── Navigation — directory mode ───────────────────────────────────────

        @kb.add("up", filter=DynamicFilter(lambda: not search_mode[0]))
        def up_handler(event):
            if self.selected_index > 0:
                self.selected_index -= 1
                self._auto_scroll()

        @kb.add("down", filter=DynamicFilter(lambda: not search_mode[0]))
        def down_handler(event):
            if self.selected_index < self._get_total_items() - 1:
                self.selected_index += 1
                self._auto_scroll()

        @kb.add("pageup", filter=DynamicFilter(lambda: not search_mode[0]))
        def pageup_handler(event):
            self.selected_index = max(0, self.selected_index - 10)
            self._auto_scroll()

        @kb.add("pagedown", filter=DynamicFilter(lambda: not search_mode[0]))
        def pagedown_handler(event):
            self.selected_index = min(self._get_total_items() - 1, self.selected_index + 10)
            self._auto_scroll()

        @kb.add("home", filter=DynamicFilter(lambda: not search_mode[0]))
        def home_key_handler(event):
            self.selected_index = 0
            self.scroll_offset = 0

        @kb.add("end", filter=DynamicFilter(lambda: not search_mode[0]))
        def end_key_handler(event):
            self.selected_index = max(0, self._get_total_items() - 1)
            self._auto_scroll()

        @kb.add("enter", filter=DynamicFilter(lambda: not search_mode[0]))
        async def enter_handler(event):
            item = self._get_item_at_index(self.selected_index)
            if not item:
                return
            if item["type"] in ("folder", "parent"):
                self._navigate_to(item)
            else:
                def do_download():
                    self._download_file(item["key"])
                    input("\nPress Enter to continue…")
                await run_in_terminal(do_download)

        @kb.add("o", filter=DynamicFilter(lambda: not search_mode[0]))
        @kb.add("l", filter=DynamicFilter(lambda: not search_mode[0]))
        async def open_handler(event):
            item = self._get_item_at_index(self.selected_index)
            if not item:
                return
            if item["type"] in ("folder", "parent"):
                self._navigate_to(item)
            else:
                def do_download():
                    self._download_file(item["key"])
                    input("\nPress Enter to continue…")
                await run_in_terminal(do_download)

        @kb.add("d", filter=DynamicFilter(lambda: not search_mode[0]))
        async def download_handler(event):
            item = self._get_item_at_index(self.selected_index)
            if item and item["type"] == "file":
                def do_download():
                    self._download_file(item["key"])
                    input("\nPress Enter to continue…")
                await run_in_terminal(do_download)

        # ── Navigation — search mode ──────────────────────────────────────────

        @kb.add("up", filter=DynamicFilter(lambda: search_mode[0]))
        def search_up_handler(event):
            if self.selected_index > 0:
                self.selected_index -= 1
                self._auto_scroll()

        @kb.add("down", filter=DynamicFilter(lambda: search_mode[0]))
        def search_down_handler(event):
            if self.selected_index < len(self.search_results) - 1:
                self.selected_index += 1
                self._auto_scroll()

        @kb.add("enter", filter=DynamicFilter(lambda: search_mode[0]))
        async def search_enter_handler(event):
            """Navigate to file's folder and download it."""
            if not self.search_results or not (0 <= self.selected_index < len(self.search_results)):
                return
            result = self.search_results[self.selected_index]
            key = result.get("key", "")

            parts = [p for p in key.split("/") if p]
            self.current_path = "/".join(parts[:-1]) + "/" if len(parts) > 1 else ""

            search_mode[0] = False
            self.is_searching = False
            self.search_buffer = ""
            self.selected_index = 0
            self.scroll_offset = 0
            self._refresh_directory()

            def do_download():
                self._download_file(key)
                input("\nPress Enter to continue…")
            await run_in_terminal(do_download)

        @kb.add("d", filter=DynamicFilter(lambda: search_mode[0]))
        async def search_download_handler(event):
            """Download directly from search results without navigating."""
            if not self.search_results or not (0 <= self.selected_index < len(self.search_results)):
                return
            result = self.search_results[self.selected_index]
            key = result.get("key", "")
            if not key.endswith("/"):
                def do_download():
                    self._download_file(key)
                    input("\nPress Enter to continue…")
                await run_in_terminal(do_download)

        # ── Misc ──────────────────────────────────────────────────────────────

        @kb.add("r")
        def refresh_handler(event):
            if self.search_engine and hasattr(self.search_engine, "invalidate_cache"):
                self.search_engine.invalidate_cache()
            if search_mode[0]:
                self._execute_search()
            else:
                self._refresh_directory()

        @kb.add("h")
        def go_home_handler(event):
            self.current_path = ""
            self.selected_index = 0
            self.scroll_offset = 0
            search_mode[0] = False
            self.is_searching = False
            self._refresh_directory()

        @kb.add("?")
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

    def _execute_search(self):
        if not self.search_buffer:
            self.search_results = []
            return
        if self.search_engine:
            try:
                self.search_results = self.search_engine.fuzzy_search(
                    self.search_buffer,
                    max_results=self.max_results,
                    extensions=self.extensions,
                )
            except Exception as e:
                self.search_results = []
                self.status_message = f"Search error: {e}"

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
┌══════════════════════════════════════════════════════════┐
║                  S3 Explorer — Help                    ║
╠══════════════════════════════════════════════════════════╣
║                                                          ║
║  Navigation                                              ║
║  ↑ / ↓        Navigate through files and folders        ║
║  PgUp/PgDn   Jump 10 items                              ║
║  Home/End    Jump to first/last item                    ║
║  Enter / o   Open folder or download file               ║
║  h           Go to bucket root                          ║
║                                                          ║
║  Search                                                  ║
║  /           Open search prompt                         ║
║  ↑ / ↓        Navigate results                          ║
║  Enter       Navigate to file's folder + download        ║
║  d           Download directly from results             ║
║  Esc         Cancel search, return to directory          ║
║                                                          ║
║  Actions                                                 ║
║  d           Download selected file                     ║
║  r           Refresh (clears search cache)              ║
║  ?           Show this help                             ║
║                                                          ║
║  Quit                                                    ║
║  q / Ctrl+C  Quit S3 Explorer                          ║
║                                                          ║
└══════════════════════════════════════════════════════════┘""")
