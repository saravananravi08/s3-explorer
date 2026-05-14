"""
Search engine with fuzzy matching for S3 Explorer.
Uses rapidfuzz for fast matching and caches the full object list so that
repeated searches don't trigger additional S3 API calls.
"""

import time
from rapidfuzz import fuzz, process as rf_process


class SearchEngine:
    """
    Handles fuzzy search over an S3 bucket.

    Object list is fetched once and cached for `cache_ttl` seconds (default 5 min).
    Call invalidate_cache() or press [r] in the UI to force a fresh fetch.
    """

    def __init__(self, s3_client, bucket, cache_ttl=300):
        self.s3_client = s3_client
        self.bucket = bucket
        self.cache_ttl = cache_ttl

        self._all_objects = []
        self._cache_loaded = False
        self._cache_time = 0.0

    # ── Cache management ──────────────────────────────────────────────────────

    def _ensure_cache(self):
        """Populate the in-memory object list if the cache is cold or stale."""
        now = time.monotonic()
        if self._cache_loaded and (now - self._cache_time) < self.cache_ttl:
            return

        objects = []
        paginator = self.s3_client.client.get_paginator("list_objects_v2")
        for page in paginator.paginate(Bucket=self.bucket, MaxKeys=1000):
            for obj in page.get("Contents", []):
                key = obj["Key"]
                if not key.endswith("/"):
                    objects.append({
                        "key": key,
                        "size": obj.get("Size", 0),
                        "last_modified": obj.get("LastModified"),
                    })

        self._all_objects = objects
        self._cache_loaded = True
        self._cache_time = now

    def invalidate_cache(self):
        """Force the next search to re-fetch from S3."""
        self._cache_loaded = False
        self._all_objects = []

    # ── Search ────────────────────────────────────────────────────────────────

    def fuzzy_search(self, query, max_results=50, extensions=None):
        """
        Fuzzy-search the bucket for objects matching *query*.

        Uses rapidfuzz partial_ratio so partial/substring matches score high.
        Results are sorted by score descending.
        """
        if not query or not query.strip():
            return []

        self._ensure_cache()
        query = query.strip()

        candidates = self._all_objects
        if extensions:
            ext_set = {e.lower().lstrip(".") for e in extensions}
            candidates = [
                o for o in candidates
                if "." in o["key"] and o["key"].rsplit(".", 1)[-1].lower() in ext_set
            ]

        if not candidates:
            return []

        keys = [o["key"] for o in candidates]

        # partial_ratio scores substrings highly, which is what we want for
        # path searches like "reports/2024" or short filename fragments.
        matches = rf_process.extract(
            query,
            keys,
            scorer=fuzz.partial_ratio,
            limit=max_results * 2,
            score_cutoff=40,
        )

        results = []
        for _key, score, idx in matches:
            results.append({**candidates[idx], "score": score})

        results.sort(key=lambda x: x["score"], reverse=True)
        return results[:max_results]

    # Keep the old name as an alias so any callers don't break
    def search(self, query, max_results=50, extensions=None):
        return self.fuzzy_search(query, max_results, extensions)

    # ── Utilities ─────────────────────────────────────────────────────────────

    def get_suggestions(self, prefix, max_results=10):
        """Return path prefix suggestions (for autocomplete)."""
        suggestions = set()
        paginator = self.s3_client.client.get_paginator("list_objects_v2")
        for page in paginator.paginate(Bucket=self.bucket, Prefix=prefix, MaxKeys=100):
            for cp in page.get("CommonPrefixes", []):
                suggestions.add(cp["Prefix"])
            for obj in page.get("Contents", []):
                parts = obj["Key"].rstrip("/").split("/")
                if len(parts) > 1:
                    suggestions.add("/".join(parts[:-1]) + "/")
        return sorted(suggestions)[:max_results]

    def get_path_parts(self, key):
        """Return breadcrumb parts for a key."""
        parts = key.rstrip("/").split("/")
        return [{"name": p, "path": "/".join(parts[: i + 1]) + "/"} for i, p in enumerate(parts)]

    @staticmethod
    def format_size(size_bytes):
        for unit in ["B", "KB", "MB", "GB", "TB"]:
            if size_bytes < 1024:
                return f"{size_bytes:.1f} {unit}"
            size_bytes /= 1024
        return f"{size_bytes:.1f} PB"
