"""Tests for InteractiveUI — rendering, navigation logic, state management."""

import pytest
from unittest.mock import MagicMock

from s3_explorer.ui import InteractiveUI


@pytest.fixture
def ui():
    from rich.console import Console
    u = InteractiveUI(Console(quiet=True), quiet=True)
    u._bucket = "test-bucket"
    u._s3_client = MagicMock()
    u._download_manager = MagicMock()
    return u


def _load_dir(ui, folders, files):
    """Populate ui with directory contents."""
    ui.current_folders = folders
    ui.current_files = [{"key": f, "size": 100} for f in files]


class TestGetItemAtIndex:
    def test_parent_item_when_in_subfolder(self, ui):
        ui.current_path = "folder/"
        _load_dir(ui, [], [])
        item = ui._get_item_at_index(0)
        assert item["type"] == "parent"

    def test_no_parent_at_root(self, ui):
        ui.current_path = ""
        _load_dir(ui, ["sub/"], [])
        item = ui._get_item_at_index(0)
        assert item["type"] == "folder"

    def test_folder_after_parent(self, ui):
        ui.current_path = "top/"
        _load_dir(ui, ["top/a/", "top/b/"], [])
        item = ui._get_item_at_index(1)
        assert item["type"] == "folder"

    def test_file_item(self, ui):
        ui.current_path = ""
        _load_dir(ui, [], ["doc.pdf"])
        item = ui._get_item_at_index(0)
        assert item["type"] == "file"
        assert item["key"] == "doc.pdf"

    def test_out_of_bounds_returns_none(self, ui):
        _load_dir(ui, [], [])
        assert ui._get_item_at_index(99) is None


class TestGetTotalItems:
    def test_counts_all_types(self, ui):
        ui.current_path = "sub/"
        _load_dir(ui, ["sub/a/"], ["sub/f.txt", "sub/g.txt"])
        assert ui._get_total_items() == 4  # parent + 1 folder + 2 files

    def test_root_no_parent(self, ui):
        ui.current_path = ""
        _load_dir(ui, ["a/"], ["b.txt"])
        assert ui._get_total_items() == 2


class TestAutoScroll:
    def test_scrolls_down_when_selection_exceeds_window(self, ui):
        ui.selected_index = 20
        ui.scroll_offset = 0
        ui._auto_scroll()
        assert ui.scroll_offset > 0

    def test_scrolls_up_when_selection_above_window(self, ui):
        ui.selected_index = 2
        ui.scroll_offset = 10
        ui._auto_scroll()
        assert ui.scroll_offset <= 2

    def test_never_negative(self, ui):
        ui.selected_index = 0
        ui.scroll_offset = 0
        ui._auto_scroll()
        assert ui.scroll_offset >= 0


class TestNavigateTo:
    def test_navigate_into_folder(self, ui):
        ui.current_path = ""
        ui._s3_client.list_objects.return_value = ([], [])
        ui._navigate_to({"type": "folder", "path": "reports/"})
        assert ui.current_path == "reports/"

    def test_navigate_to_parent_one_level(self, ui):
        ui.current_path = "reports/"
        ui._s3_client.list_objects.return_value = ([], [])
        ui._navigate_to({"type": "parent"})
        assert ui.current_path == ""

    def test_navigate_to_parent_two_levels(self, ui):
        ui.current_path = "a/b/"
        ui._s3_client.list_objects.return_value = ([], [])
        ui._navigate_to({"type": "parent"})
        assert ui.current_path == "a/"

    def test_navigate_to_parent_three_levels(self, ui):
        ui.current_path = "a/b/c/"
        ui._s3_client.list_objects.return_value = ([], [])
        ui._navigate_to({"type": "parent"})
        assert ui.current_path == "a/b/"

    def test_resets_selection_on_navigation(self, ui):
        ui.selected_index = 5
        ui.scroll_offset = 3
        ui.current_path = "folder/"
        ui._s3_client.list_objects.return_value = ([], [])
        ui._navigate_to({"type": "parent"})
        assert ui.selected_index == 0
        assert ui.scroll_offset == 0

    def test_clears_status_message(self, ui):
        ui.status_message = "old error"
        ui.current_path = ""
        ui._s3_client.list_objects.return_value = ([], [])
        ui._navigate_to({"type": "folder", "path": "sub/"})
        assert ui.status_message == ""


class TestRefreshDirectory:
    def test_populates_files_and_folders(self, ui):
        ui._s3_client.list_objects.return_value = (
            ["folder/"],
            [{"key": "file.txt", "size": 42}],
        )
        ui._refresh_directory()
        assert "folder/" in ui.current_folders
        assert any(f["key"] == "file.txt" for f in ui.current_files)

    def test_sets_status_on_error(self, ui):
        ui._s3_client.list_objects.side_effect = Exception("timeout")
        ui._refresh_directory()
        assert "timeout" in ui.status_message

    def test_converts_plain_strings_to_dicts(self, ui):
        ui._s3_client.list_objects.return_value = ([], ["plain_string.txt"])
        ui._refresh_directory()
        assert ui.current_files[0]["key"] == "plain_string.txt"


class TestFormatSize:
    @pytest.mark.parametrize("size,expected", [
        (0, "0 B"),
        (512, "512.0 B"),
        (1024, "1.0 KB"),
        (1536, "1.5 KB"),
        (1024 ** 2, "1.0 MB"),
        (1024 ** 3, "1.0 GB"),
    ])
    def test_units(self, ui, size, expected):
        assert ui._format_size(size) == expected


class TestRenderDirectoryView:
    def test_shows_bucket_name(self, ui):
        _load_dir(ui, [], [])
        output = ui._render_directory_view()
        assert "test-bucket" in output

    def test_shows_current_path(self, ui):
        ui.current_path = "reports/2024/"
        _load_dir(ui, [], [])
        output = ui._render_directory_view()
        assert "reports/2024/" in output

    def test_shows_status_message(self, ui):
        ui.status_message = "Something went wrong"
        _load_dir(ui, [], [])
        output = ui._render_directory_view()
        assert "Something went wrong" in output

    def test_shows_files_and_folders(self, ui):
        ui.current_path = ""
        _load_dir(ui, ["docs/"], ["readme.txt"])
        output = ui._render_directory_view()
        assert "docs" in output
        assert "readme.txt" in output


class TestRenderSearchView:
    def test_shows_search_buffer(self, ui):
        ui.search_buffer = "invoices"
        ui.search_results = []
        output = ui._render_search_view()
        assert "invoices" in output

    def test_shows_no_results_message(self, ui):
        ui.search_buffer = "xyz"
        ui.search_results = []
        output = ui._render_search_view()
        assert "No results" in output

    def test_shows_result_count(self, ui):
        ui.search_buffer = "report"
        ui.search_results = [{"key": f"file{i}.txt", "size": 0, "score": 80} for i in range(5)]
        output = ui._render_search_view()
        assert "5" in output

    def test_shows_status_message(self, ui):
        ui.search_buffer = "x"
        ui.search_results = []
        ui.status_message = "Search failed"
        output = ui._render_search_view()
        assert "Search failed" in output


class TestExecuteSearch:
    def test_populates_search_results(self, ui):
        mock_engine = MagicMock()
        mock_engine.fuzzy_search.return_value = [{"key": "found.txt", "size": 0, "score": 90}]
        ui.search_engine = mock_engine
        ui.search_buffer = "found"
        ui._execute_search()
        assert len(ui.search_results) == 1

    def test_empty_buffer_clears_results(self, ui):
        ui.search_results = [{"key": "stale"}]
        ui.search_buffer = ""
        ui._execute_search()
        assert ui.search_results == []

    def test_search_error_sets_status(self, ui):
        mock_engine = MagicMock()
        mock_engine.fuzzy_search.side_effect = Exception("S3 error")
        ui.search_engine = mock_engine
        ui.search_buffer = "query"
        ui._execute_search()
        assert ui.search_results == []
        assert "S3 error" in ui.status_message
