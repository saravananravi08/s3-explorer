# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.1.0] - 2026-05-14

### Added
- **Inline live filter** — press `/` to enter filter mode; the current directory listing
  filters on every keystroke with no extra S3 API calls. Works exactly like browser Ctrl+F.
- **Filter highlight** — matched portion of each filename highlighted in yellow.
- **Modified date column** — `LastModified` date (YYYY-MM-DD) shown in directory listing.
- **93-test suite** — full unit test coverage across all modules; no AWS credentials needed
  (all S3 calls mocked via `unittest.mock`).
- `S3Client.test_connection()` — uses `head_bucket` to verify access without requiring
  the `s3:ListAllMyBuckets` permission that `list_buckets()` demanded.

### Fixed
- **TUI terminal corruption** — bare `input()` calls inside a full-screen prompt_toolkit
  app corrupted the terminal. All interactive I/O now uses `run_in_terminal()` (from
  `prompt_toolkit.application`, not the non-existent `app.run_in_terminal` method).
- **Search mode navigation** — `↑`/`↓`/`Enter`/`d` key bindings were filtered out in
  search mode, making results unnavigable.
- **Platform detection** — `os.name == "darwin"` is always `False` on macOS (returns
  `"posix"`); replaced with `sys.platform == "darwin"` / `"win32"`.
- **Connection test permission** — startup check used `list_buckets()` which requires
  `s3:ListAllMyBuckets`. Replaced with `head_bucket()` on the target bucket only.
- **Parent navigation** — multi-branch parent-path logic simplified to a clean
  list-comprehension that strips empty segments; handles all nesting depths correctly.
- **Error handling** — `_refresh_directory()` now catches S3 exceptions and surfaces
  them as a status message in the UI rather than silently resetting state.

### Performance
- **Search caching** — `SearchEngine` now loads all object keys into memory on first
  search and caches them for 5 minutes. Subsequent searches are instant (no S3 calls).
  Cache is invalidated by pressing `r` (refresh).
- **rapidfuzz** — replaced `difflib.SequenceMatcher` with `rapidfuzz.fuzz.partial_ratio`
  via `process.extract`; significantly faster and handles path-fragment queries better.

### Changed
- **Search UX completely redesigned** — the old flow (terminal prompt → Enter → separate
  results screen) is replaced by inline directory filtering described above.
- `_render()` replaces `_render_directory_view()` and `_render_search_view()` — single
  render path with an optional filter bar.
- Filter clears automatically when navigating into a subfolder.

---

## [1.0.0] - 2025-05-14

### Added
- Initial release of S3 Explorer CLI
- Interactive terminal UI with keyboard navigation
- Fuzzy search with debounced input (300ms)
- Folder navigation and file browsing
- Direct file downloads to Downloads folder
- AWS credentials support via command line and environment variables
- Multiple S3 bucket support
- File size display (human-readable format)
- Extension filtering (`-e pdf,xlsx`)
- Max results configuration
- Profile support for saved credentials
- Recent buckets tracking
- Breadcrumb navigation
- PgUp/PgDn, Home/End key support
