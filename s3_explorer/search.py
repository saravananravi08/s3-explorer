"""
Search engine with fuzzy matching for S3 Explorer
"""

import re
from difflib import SequenceMatcher


class SearchEngine:
    """
    Handles search operations with fuzzy matching
    Debounce is handled in the UI layer
    """

    def __init__(self, s3_client, bucket):
        self.s3_client = s3_client
        self.bucket = bucket
        self._cache = []
        self._cache_time = 0

    def search(self, query, max_results=50, extensions=None):
        """
        Search for objects matching query
        Uses fuzzy matching for better results
        """
        if not query or len(query.strip()) == 0:
            return []

        query = query.strip()
        results = []

        # Use paginated search for fresh results
        paginator = self.s3_client.client.get_paginator("list_objects_v2")
        pages = paginator.paginate(Bucket=self.bucket, MaxKeys=1000)

        for page in pages:
            if "Contents" in page:
                for obj in page["Contents"]:
                    key = obj["Key"]

                    # Skip folders
                    if key.endswith("/"):
                        continue

                    # Apply extension filter
                    if extensions:
                        ext = key.split(".")[-1].lower() if "." in key else ""
                        if ext not in extensions:
                            continue

                    # Check if query matches
                    match = self._match_score(query, key)
                    if match > 0:
                        results.append({
                            "key": key,
                            "score": match,
                            "size": obj.get("Size", 0),
                            "last_modified": obj.get("LastModified")
                        })

            if len(results) >= max_results * 2:  # Get more for sorting
                break

        # Sort by score (highest first)
        results.sort(key=lambda x: x["score"], reverse=True)

        return results[:max_results]

    def fuzzy_search(self, query, max_results=50, extensions=None):
        """
        Fuzzy search that finds similar results even with typos
        """
        if not query or len(query.strip()) == 0:
            return []

        query = query.strip().lower()
        results = []

        # Split query into words for partial matching
        query_parts = query.split()
        query_length = len(query)

        paginator = self.s3_client.client.get_paginator("list_objects_v2")
        pages = paginator.paginate(Bucket=self.bucket, MaxKeys=1000)

        for page in pages:
            if "Contents" in page:
                for obj in page["Contents"]:
                    key = obj["Key"]

                    if key.endswith("/"):
                        continue

                    if extensions:
                        ext = key.split(".")[-1].lower() if "." in key else ""
                        if ext not in extensions:
                            continue

                    key_lower = key.lower()

                    # Calculate multiple match scores
                    scores = []

                    # 1. Exact substring match (highest score)
                    if query in key_lower:
                        scores.append((100, "exact_substring"))
                    else:
                        # 2. SequenceMatcher for fuzzy match
                        ratio = SequenceMatcher(None, query, key_lower).ratio()
                        scores.append((int(ratio * 80), "fuzzy"))

                        # 3. All query parts must be present somewhere
                        all_parts_found = all(part in key_lower for part in query_parts)
                        if all_parts_found and len(query_parts) > 1:
                            scores.append((60, "all_parts"))

                        # 4. Prefix match
                        if key_lower.startswith(query):
                            scores.append((90, "prefix"))
                        elif key_lower.startswith(query.split("/")[-1] if "/" in query else query[:3]):
                            scores.append((50, "partial_prefix"))

                        # 5. Filename match (ignore path)
                        filename = key.split("/")[-1].lower()
                        filename_ratio = SequenceMatcher(None, query, filename).ratio()
                        if filename_ratio > 0.6:
                            scores.append((int(filename_ratio * 70), "filename"))

                    # Use best score
                    best_score = max(scores) if scores else (0, "none")

                    if best_score[0] > 0:
                        results.append({
                            "key": key,
                            "score": best_score[0],
                            "match_type": best_score[1],
                            "size": obj.get("Size", 0),
                            "last_modified": obj.get("LastModified")
                        })

            if len(results) >= max_results * 3:
                break

        # Sort by score
        results.sort(key=lambda x: x["score"], reverse=True)
        return results[:max_results]

    def _match_score(self, query, key):
        """Calculate match score between query and key"""
        query = query.lower()
        key_lower = key.lower()

        # Exact contains (highest priority)
        if query in key_lower:
            # Higher score for exact word boundaries
            if re.search(rf'\b{re.escape(query)}\b', key_lower):
                return 100
            return 90

        # Prefix match
        if key_lower.startswith(query):
            return 85

        # Check if all query words are in the key
        query_words = query.split()
        key_words = key_lower.split("/")

        all_found = all(qw in "/".join(key_words) for qw in query_words)
        if all_found:
            return 75

        # Fuzzy match using SequenceMatcher
        ratio = SequenceMatcher(None, query, key_lower).ratio()
        return int(ratio * 60) if ratio > 0.4 else 0

    def get_suggestions(self, prefix, max_results=10):
        """
        Get path suggestions based on prefix
        Useful for autocomplete
        """
        suggestions = set()

        paginator = self.s3_client.client.get_paginator("list_objects_v2")
        pages = paginator.paginate(Bucket=self.bucket, Prefix=prefix, MaxKeys=100)

        for page in pages:
            if "CommonPrefixes" in page:
                for cp in page["CommonPrefixes"]:
                    suggestions.add(cp["Prefix"])

            if "Contents" in page:
                for obj in page["Contents"]:
                    key = obj["Key"]
                    # Add parent directories as suggestions
                    parts = key.rstrip("/").split("/")
                    if len(parts) > 1:
                        suggestions.add("/".join(parts[:-1]) + "/")

        return sorted(list(suggestions))[:max_results]

    def get_path_parts(self, key):
        """Extract path parts from a key for breadcrumb display"""
        parts = key.rstrip("/").split("/")
        return [{"name": p, "path": "/".join(parts[:i+1]) + "/"} for i, p in enumerate(parts)]

    @staticmethod
    def format_size(size_bytes):
        """Format bytes to human readable size"""
        for unit in ["B", "KB", "MB", "GB", "TB"]:
            if size_bytes < 1024:
                return f"{size_bytes:.1f} {unit}"
            size_bytes /= 1024
        return f"{size_bytes:.1f} PB"