"""Tests for SearchEngine — fuzzy search and cache behaviour."""

import time
import pytest
from unittest.mock import MagicMock

from s3_explorer.search import SearchEngine


def _make_engine(keys):
    """Return a SearchEngine whose cache is pre-populated with *keys*."""
    mock_client = MagicMock()
    engine = SearchEngine(mock_client, "bucket")
    engine._all_objects = [{"key": k, "size": i * 100} for i, k in enumerate(keys)]
    engine._cache_loaded = True
    engine._cache_time = time.monotonic()
    return engine


class TestFuzzySearch:
    def test_exact_substring_match(self):
        engine = _make_engine(["reports/2024/january.pdf", "data/unrelated.csv"])
        results = engine.fuzzy_search("january")
        keys = [r["key"] for r in results]
        assert "reports/2024/january.pdf" in keys

    def test_partial_path_match(self):
        engine = _make_engine([
            "documents/invoices/inv-001.pdf",
            "documents/invoices/inv-002.pdf",
            "other/stuff.txt",
        ])
        results = engine.fuzzy_search("invoices")
        keys = [r["key"] for r in results]
        assert "documents/invoices/inv-001.pdf" in keys
        assert "documents/invoices/inv-002.pdf" in keys

    def test_no_results_below_cutoff(self):
        engine = _make_engine(["zzz_totally_unrelated_xqz.bin"])
        results = engine.fuzzy_search("january")
        assert results == []

    def test_empty_query_returns_nothing(self):
        engine = _make_engine(["file.txt"])
        assert engine.fuzzy_search("") == []
        assert engine.fuzzy_search("   ") == []

    def test_results_sorted_by_score_desc(self):
        engine = _make_engine([
            "archive/old-report-summary.pdf",
            "reports/report.pdf",          # stronger match for "report"
            "documents/misc.txt",
        ])
        results = engine.fuzzy_search("report")
        scores = [r["score"] for r in results]
        assert scores == sorted(scores, reverse=True)

    def test_extension_filter(self):
        engine = _make_engine([
            "data/file.csv",
            "data/file.pdf",
            "data/file.xlsx",
        ])
        results = engine.fuzzy_search("file", extensions=["pdf"])
        keys = [r["key"] for r in results]
        assert all(k.endswith(".pdf") for k in keys)
        assert "data/file.csv" not in keys

    def test_extension_filter_dot_prefix_normalised(self):
        engine = _make_engine(["doc.pdf", "doc.csv"])
        results = engine.fuzzy_search("doc", extensions=[".pdf"])
        keys = [r["key"] for r in results]
        assert "doc.pdf" in keys
        assert "doc.csv" not in keys

    def test_max_results_respected(self):
        keys = [f"file{i}.txt" for i in range(100)]
        engine = _make_engine(keys)
        results = engine.fuzzy_search("file", max_results=10)
        assert len(results) <= 10

    def test_results_include_size(self):
        engine = _make_engine(["report.pdf"])
        results = engine.fuzzy_search("report")
        assert "size" in results[0]

    def test_search_alias(self):
        engine = _make_engine(["january.pdf"])
        assert engine.search("january") == engine.fuzzy_search("january")


class TestCache:
    def _make_paginator(self, keys):
        page = {"Contents": [{"Key": k, "Size": 10} for k in keys]}
        pag = MagicMock()
        pag.paginate.return_value = [page]
        return pag

    def test_cache_populated_on_first_search(self):
        mock_s3 = MagicMock()
        mock_s3.client.get_paginator.return_value = self._make_paginator(["a.txt"])
        engine = SearchEngine(mock_s3, "bucket")
        assert not engine._cache_loaded
        engine.fuzzy_search("a")
        assert engine._cache_loaded
        assert len(engine._all_objects) == 1

    def test_second_search_does_not_re_fetch(self):
        mock_s3 = MagicMock()
        mock_s3.client.get_paginator.return_value = self._make_paginator(["a.txt"])
        engine = SearchEngine(mock_s3, "bucket")
        engine.fuzzy_search("a")
        engine.fuzzy_search("a")
        assert mock_s3.client.get_paginator.call_count == 1

    def test_invalidate_cache_forces_refetch(self):
        mock_s3 = MagicMock()
        mock_s3.client.get_paginator.return_value = self._make_paginator(["a.txt"])
        engine = SearchEngine(mock_s3, "bucket")
        engine.fuzzy_search("a")
        engine.invalidate_cache()
        assert not engine._cache_loaded
        engine.fuzzy_search("a")
        assert mock_s3.client.get_paginator.call_count == 2

    def test_stale_cache_triggers_refetch(self):
        mock_s3 = MagicMock()
        mock_s3.client.get_paginator.return_value = self._make_paginator(["a.txt"])
        engine = SearchEngine(mock_s3, "bucket", cache_ttl=0)  # immediately stale
        engine.fuzzy_search("a")
        engine.fuzzy_search("a")
        assert mock_s3.client.get_paginator.call_count == 2

    def test_folder_markers_excluded_from_cache(self):
        mock_s3 = MagicMock()
        page = {
            "Contents": [
                {"Key": "folder/", "Size": 0},
                {"Key": "folder/file.txt", "Size": 50},
            ]
        }
        mock_s3.client.get_paginator.return_value.paginate.return_value = [page]
        engine = SearchEngine(mock_s3, "bucket")
        engine._ensure_cache()
        keys = [o["key"] for o in engine._all_objects]
        assert "folder/" not in keys
        assert "folder/file.txt" in keys
