# S3 Explorer

An interactive CLI for browsing and downloading files from AWS S3 buckets — with **instant inline filtering**, keyboard navigation, and a clean terminal UI.

![Python](https://img.shields.io/badge/python-3.8+-green) ![License](https://img.shields.io/badge/license-MIT-yellow)

---

## Features

- **Inline live filter** — press `/`, type, and the listing filters instantly (no extra S3 calls)
- **Fuzzy match highlight** — matched text highlighted in yellow as you type
- **Keyboard navigation** — arrow keys, PgUp/PgDn, Home/End
- **Date column** — shows `LastModified` date for every file
- **File size display** — human-readable (B / KB / MB / GB)
- **Download with progress** — rich progress bar, duplicate-safe filenames
- **Folder navigation** — browse nested S3 prefixes like a filesystem
- **Profile support** — save and load named credential sets
- **Recent buckets** — quick access to previously used buckets

---

## Requirements

- Python 3.8+
- AWS credentials with at least `s3:GetBucketLocation`, `s3:ListBucket`, `s3:GetObject`

### Dependencies

```
boto3          AWS SDK
click          CLI argument parsing
rich           Terminal formatting and download progress
rapidfuzz      Fast fuzzy matching
prompt-toolkit Full-screen TUI
```

---

## Installation

```bash
# 1. Clone
git clone https://github.com/fabulate-global/s3-explorer.git
cd s3-explorer

# 2. Create virtual environment
uv venv .venv && source .venv/bin/activate
# or: python -m venv .venv && source .venv/bin/activate

# 3. Install dependencies
uv pip install -r requirements.txt
# or: pip install -r requirements.txt

# 4. (Optional) install as a command
uv pip install -e .
# Now you can run: s3-explorer --help
```

---

## Quick Start

```bash
# With explicit credentials
python -m s3_explorer -k AKIAXXXX -s SECRET -r ap-southeast-2 -b my-bucket

# Using environment variables
export AWS_ACCESS_KEY_ID=AKIAXXXX
export AWS_SECRET_ACCESS_KEY=your-secret
export AWS_DEFAULT_REGION=ap-southeast-2
python -m s3_explorer -b my-bucket

# Using a saved profile
python -m s3_explorer --profile work
```

---

## Command-Line Options

| Option | Short | Default | Description |
|--------|-------|---------|-------------|
| `--access-key` | `-k` | `AWS_ACCESS_KEY_ID` env | AWS Access Key ID |
| `--secret-key` | `-s` | `AWS_SECRET_ACCESS_KEY` env | AWS Secret Access Key |
| `--region` | `-r` | `us-east-1` | AWS Region |
| `--bucket` | `-b` | *(required)* | S3 Bucket name |
| `--download-dir` | `-d` | `~/Downloads/s3-explorer` | Download directory |
| `--max-results` | `-m` | `50` | Max results shown |
| `--ext` | `-e` | *(none)* | Filter by extensions, e.g. `pdf,xlsx` |
| `--profile` | `-p` | *(none)* | Load a saved credential profile |
| `--quiet` | `-q` | `false` | Suppress info messages |

---

## Keyboard Reference

### Navigation

| Key | Action |
|-----|--------|
| `↑` / `↓` | Move selection up / down |
| `PgUp` / `PgDn` | Jump 10 items |
| `Home` / `End` | Jump to first / last item |
| `Enter` / `o` | Open folder or download file |
| `h` | Go to bucket root |

### Inline Filter  *(like browser Ctrl+F)*

| Key | Action |
|-----|--------|
| `/` | Enter filter mode — start typing to filter the current listing |
| *any char* | Append to filter; listing updates on every keystroke |
| `Backspace` | Edit filter; on empty filter → exit filter mode |
| `Esc` | Clear filter and show all items |

Filtering works on the **already-loaded directory listing** — no extra S3 calls.
Matched characters are highlighted in yellow.

### Actions

| Key | Action |
|-----|--------|
| `d` | Download selected file |
| `r` | Refresh current directory |
| `?` | Show help |
| `q` / `Ctrl+C` | Quit |

---

## What It Looks Like

### Directory view

```
  ═══ S3 Explorer — s3://my-bucket/reports/ ═══

  #    Type   Name                                       Size       Modified
  ──── ────── ────────────────────────────────────────── ────────── ────────────

❯ 1    📂     ..                                         -          -
  2    📁     2024/                                      -          -
  3    📁     2023/                                      -          -
  4    📄     summary.pdf                                1.2 MB     2024-11-03
  5    📄     annual-report.xlsx                         450.0 KB   2024-10-15

  Folders: 2 | Files: 2 | items 1–5 of 5
  [↑↓] Navigate  [Enter/o] Open  [d] Download  [/] Filter  [r] Refresh  [?] Help  [q] Quit
```

### With filter active (press `/` then type)

```
  ═══ S3 Explorer — s3://my-bucket/reports/ ═══
  🔍  annual▌  (1 of 4 shown)
  [Backspace] Edit  [Esc] Clear  [↑↓] Navigate  [Enter] Open  [d] Download

  #    Type   Name                                       Size       Modified
  ──── ────── ────────────────────────────────────────── ────────── ────────────

❯ 1    📄     annual-report.xlsx                         450.0 KB   2024-10-15

  filtered 1/4
```

---

## Download Behaviour

- Default download directory: `~/Downloads/s3-explorer/`  
  (Linux: uses `$XDG_DOWNLOAD_DIR/s3-explorer/` if set)
- Override with `--download-dir /path/to/folder`
- Duplicate filenames get a timestamp suffix: `report_20241103_153022.pdf`
- Rich progress bar shown during download

---

## Saved Profiles

Create `~/.config/s3-explorer/profiles.json`:

```json
{
  "work": {
    "access_key": "AKIA...",
    "secret_key": "...",
    "region": "ap-southeast-2",
    "bucket": "work-bucket"
  },
  "personal": {
    "access_key": "AKIA...",
    "secret_key": "...",
    "region": "us-east-1",
    "bucket": "personal-bucket"
  }
}
```

Load with: `python -m s3_explorer --profile work`

Configuration files live in `~/.config/s3-explorer/`:

```
~/.config/s3-explorer/
├── profiles.json   # Named credential profiles
└── recent.json     # Last 5 used buckets (auto-saved)
```

---

## Project Structure

```
s3-explorer/
├── s3_explorer/
│   ├── __init__.py     Package exports
│   ├── __main__.py     Entry point  (python -m s3_explorer)
│   ├── main.py         CLI argument parsing (click)
│   ├── client.py       boto3 S3 wrapper with pagination
│   ├── search.py       Fuzzy search engine (rapidfuzz, cached)
│   ├── ui.py           Interactive TUI (prompt_toolkit)
│   ├── download.py     Download manager with progress bar
│   └── config.py       Profile and recent-bucket storage
├── tests/
│   ├── test_client.py
│   ├── test_config.py
│   ├── test_download.py
│   ├── test_search.py
│   └── test_ui.py
├── pyproject.toml
└── requirements.txt
```

---

## Running Tests

```bash
source .venv/bin/activate
python -m pytest tests/ -v
# 93 tests, no AWS credentials required (all S3 calls are mocked)
```

---

## IAM Minimum Permissions

```json
{
  "Effect": "Allow",
  "Action": [
    "s3:ListBucket",
    "s3:GetBucketLocation",
    "s3:GetObject"
  ],
  "Resource": [
    "arn:aws:s3:::your-bucket-name",
    "arn:aws:s3:::your-bucket-name/*"
  ]
}
```

---

## Troubleshooting

| Error | Fix |
|-------|-----|
| `InvalidAccessKeyId` | Key is wrong or expired — create a new one in AWS IAM |
| `SignatureDoesNotMatch` | Secret key is wrong |
| `NoSuchBucket` / 404 | Bucket name or region is incorrect |
| `AccessDenied` | IAM policy needs `s3:ListBucket` + `s3:GetObject` on the bucket |
| `No module named 's3_explorer'` | Run from project root with venv activated |
| Slow first listing | Large buckets take longer; use `--ext` to pre-filter by extension |

---

## License

MIT — see [LICENSE](LICENSE).
