"""Tests for InteractiveUI — rendering, navigation logic, inline filter, state."""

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
    ui.current_folders = folders
    ui.current_files = [{"key": f, "size": 100} for f in files]


# ── _get_all_items / _get_filtered_items ──────────────────────────────────────

class TestGetAllItems:
    def test_parent_item_when_in_subfolder(self, ui):
        ui.current_path = "folder/"
        _load_dir(ui, [], [])
        items = ui._get_all_items()
        assert items[0]["type"] == "parent"

    def test_no_parent_at_root(self, ui):
        ui.current_path = ""
        _load_dir(ui, ["sub/"], [])
        assert ui._get_all_items()[0]["type"] == "folder"

    def test_includes_folders_and_files(self, ui):
        _load_dir(ui, ["a/"], ["b.txt"])
        types = {i["type"] for i in ui._get_all_items()}
        assert "folder" in types
        assert "file" in types


class TestGetFilteredItems:
    def test_no_filter_returns_all(self, ui):
        ui.filter_buffer = ""
        _load_dir(ui, ["alpha/"], ["beta.txt", "gamma.pdf"])
        assert len(ui._get_filtered_items()) == 3

    def test_filter_matches_filename(self, ui):
        _load_dir(ui, ["reports/"], ["social_report.pdf", "invoice.pdf"])
        ui.filter_buffer = "social"
        items = ui._get_filtered_items()
        names = [i["name"] for i in items]
        assert "social_report.pdf" in names
        assert "invoice.pdf" not in names

    def test_filter_matches_folder(self, ui):
        _load_dir(ui, ["social/", "finance/"], [])
        ui.filter_buffer = "soc"
        items = ui._get_filtered_items()
        names = [i["name"] for i in items]
        assert "social" in names
        assert "finance" not in names

    def test_filter_is_case_insensitive(self, ui):
        _load_dir(ui, [], ["SocialMedia.pdf"])
        ui.filter_buffer = "social"
        items = ui._get_filtered_items()
        assert len(items) == 1

    def test_parent_always_included_when_filtering(self, ui):
        ui.current_path = "sub/"
        _load_dir(ui, [], ["file.txt"])
        ui.filter_buffer = "zzz"
        items = ui._get_filtered_items()
        types = [i["type"] for i in items]
        assert "parent" in types

    def test_no_match_returns_only_parent(self, ui):
        ui.current_path = "sub/"
        _load_dir(ui, ["other/"], ["unrelated.txt"])
        ui.filter_buffer = "xxxxxx"
        items = ui._get_filtered_items()
        assert all(i["type"] == "parent" for i in items)


class TestGetItemAtIndex:
    def test_returns_correct_item(self, ui):
        ui.current_path = ""
        _load_dir(ui, [], ["doc.pdf"])
        item = ui._get_item_at_index(0)
        assert item["type"] == "file"
        assert item["key"] == "doc.pdf"

    def test_out_of_bounds_returns_none(self, ui):
        _load_dir(ui, [], [])
        assert ui._get_item_at_index(99) is None

    def test_respects_active_filter(self, ui):
        _load_dir(ui, [], ["match.pdf", "other.txt"])
        ui.filter_buffer = "match"
        item = ui._get_item_at_index(0)
        assert item["name"] == "match.pdf"


class TestGetTotalItems:
    def test_unfiltered_count(self, ui):
        ui.current_path = "sub/"
        _load_dir(ui, ["sub/a/"], ["sub/f.txt", "sub/g.txt"])
        assert ui._get_total_items() == 4  # parent + 1 folder + 2 files

    def test_filtered_count(self, ui):
        _load_dir(ui, ["alpha/", "beta/"], ["alpha_file.txt"])
        ui.filter_buffer = "alpha"
        assert ui._get_total_items() == 2  # folder "alpha" + file "alpha_file.txt"


# ── _auto_scroll ──────────────────────────────────────────────────────────────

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


# ── _navigate_to ──────────────────────────────────────────────────────────────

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


# ── _refresh_directory ────────────────────────────────────────────────────────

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
        ui._s3_client.list_objects.return_value = ([], ["plain.txt"])
        ui._refresh_directory()
        assert ui.current_files[0]["key"] == "plain.txt"


# ── _format_size ──────────────────────────────────────────────────────────────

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


# ── _render ───────────────────────────────────────────────────────────────────

class TestRender:
    def test_shows_bucket_name(self, ui):
        _load_dir(ui, [], [])
        assert "test-bucket" in ui._render()

    def test_shows_current_path(self, ui):
        ui.current_path = "reports/2024/"
        _load_dir(ui, [], [])
        assert "reports/2024/" in ui._render()

    def test_shows_status_message(self, ui):
        ui.status_message = "Something went wrong"
        _load_dir(ui, [], [])
        assert "Something went wrong" in ui._render()

    def test_shows_files_and_folders(self, ui):
        _load_dir(ui, ["docs/"], ["readme.txt"])
        output = ui._render()
        assert "docs" in output
        assert "readme.txt" in output

    def test_shows_filter_bar_when_filtering(self, ui):
        ui.filter_buffer = "social"
        ui.filter_mode = True
        _load_dir(ui, [], [])
        output = ui._render()
        assert "social" in output
        assert "🔍" in output

    def test_shows_no_matches_message(self, ui):
        _load_dir(ui, [], ["unrelated.txt"])
        ui.filter_buffer = "zzz"
        output = ui._render()
        assert "No matches" in output

    def test_shows_match_highlight(self, ui):
        _load_dir(ui, [], ["social_report.pdf"])
        ui.filter_buffer = "social"
        ui.filter_mode = True
        output = ui._render()
        assert "social" in output

    def test_filter_count_shown(self, ui):
        _load_dir(ui, [], ["social.pdf", "invoice.pdf"])
        ui.filter_buffer = "social"
        output = ui._render()
        # should show "1 of 2 shown" or similar
        assert "1 of 2" in output
