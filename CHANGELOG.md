# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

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
- Recent buckets history
- Rich terminal UI with ANSI colors
- Comprehensive documentation (README.md, QUICKREF.md)
- Run script for quick start

### Features
- 🔍 Fuzzy search across all file paths
- ⌨️ Full keyboard navigation (↑↓, Enter, /)
- ⏱️ 300ms debounce for search
- 📁 Folder traversal with breadcrumb display
- ⬇️ Direct downloads with progress
- 🎨 Rich colorful terminal UI
- 💾 Profile and configuration management

### Components
- `main.py` - CLI argument parsing and entry point
- `client.py` - S3 boto3 client wrapper
- `search.py` - Fuzzy search engine with rapidfuzz
- `ui.py` - Interactive prompt_toolkit UI
- `download.py` - Download manager with progress
- `config.py` - Configuration and profile management

### Dependencies
- boto3>=1.26.0
- click>=8.0.0
- rich>=13.0.0
- rapidfuzz>=3.0.0
- prompt-toolkit>=3.0.0

---

## [Unreleased]

### Planned
- [ ] Batch file downloads
- [ ] AWS Profile support (via ~/.aws/credentials)
- [ ] File upload to S3
- [ ] File deletion
- [ ] Copy/move between buckets
- [ ] File preview (images, text)
- [ ] Tab completion for paths
- [ ] Configuration editing command
- [ ] Windows terminal improvements
- [ ] Unit tests

---

## Migration Guide

### From v0.x to v1.0.0
Initial release, no migration needed.

### Upgrading
```bash
# Pull latest changes
git pull

# Update dependencies
uv pip install -r requirements.txt --upgrade
```