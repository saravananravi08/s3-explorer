# S3 Explorer

An interactive CLI tool for browsing and downloading files from AWS S3 buckets with fuzzy search, keyboard navigation, and beautiful terminal UI.

![S3 Explorer](https://img.shields.io/badge/version-1.0.0-blue) ![Python](https://img.shields.io/badge/python-3.8+-green) ![License](https://img.shields.io/badge/license-MIT-yellow)

---

## 📋 Table of Contents

- [Features](#-features)
- [Requirements](#-requirements)
- [Installation](#-installation)
- [Quick Start](#-quick-start)
- [Usage](#-usage)
- [Commands](#-commands)
- [Configuration](#-configuration)
- [FAQ](#-faq)
- [Troubleshooting](#-troubleshooting)
- [License](#-license)

---

## ✨ Features

### Core Features
- 🔍 **Fuzzy Search** - Find files quickly with intelligent fuzzy matching
- ⌨️ **Keyboard Navigation** - Full keyboard control with arrow keys
- ⏱️ **Debounced Input** - 300ms debounce to avoid excessive API calls
- 📁 **Folder Navigation** - Browse through S3 bucket structure
- ⬇️ **Direct Downloads** - Download files to your Downloads folder
- 🎨 **Rich Terminal UI** - Beautiful, colorful output with ANSI formatting

### Advanced Features
- 💾 **Profile Support** - Save and load credentials for quick access
- 🔄 **Recent Buckets** - Quick access to recently used buckets
- 📊 **File Size Display** - Human-readable file sizes
- 🏠 **Breadcrumb Navigation** - Clear path display
- 🔍 **Extension Filtering** - Filter search by file types (pdf, xlsx, etc.)
- ⚡ **Fast Fuzzy Matching** - Uses rapidfuzz for efficient matching

---

## 📦 Requirements

- Python 3.8 or higher
- AWS Account with valid credentials
- Internet connection (for S3 access)

### Python Packages
- `boto3` - AWS SDK for Python
- `click` - CLI framework
- `rich` - Rich terminal formatting
- `rapidfuzz` - Fuzzy string matching
- `prompt-toolkit` - Advanced terminal UI

---

## 🚀 Installation

### 1. Clone or Download

```bash
# If you already have the project
cd /home/saravananravi/Documents/s3-explorer

# Or clone via git (if you have git)
git clone https://github.com/your-repo/s3-explorer.git
cd s3-explorer
```

### 2. Create Virtual Environment (Recommended)

```bash
# Using uv (recommended)
uv venv .venv
source .venv/bin/activate

# Or using virtualenv
python -m venv .venv
source .venv/bin/activate  # Linux/macOS
# or
.venv\Scripts\activate      # Windows

# Or using pip
python -m venv .venv
source .venv/bin/activate
```

### 3. Install Dependencies

```bash
# Using uv (recommended)
uv pip install -r requirements.txt

# Or using pip
pip install -r requirements.txt
```

### 4. Install as Package (Optional)

```bash
# Install in editable mode
uv pip install -e .

# Now you can use 's3-explorer' command directly
s3-explorer --help
```

---

## 🏃 Quick Start

### Basic Usage

```bash
# Activate environment
source .venv/bin/activate

# Run with credentials
python -m s3_explorer \
  --access-key AKIAXXXXXXXXXXXX \
  --secret-key your-secret-key \
  --region us-east-1 \
  --bucket my-bucket-name
```

### With Environment Variables

```bash
# Set environment variables
export AWS_ACCESS_KEY_ID=your-access-key
export AWS_SECRET_ACCESS_KEY=your-secret-key
export AWS_DEFAULT_REGION=us-east-1

# Run without specifying credentials
python -m s3_explorer --bucket my-bucket-name
```

### Quick Demo

```bash
# Minimal run (will prompt for missing credentials)
python -m s3_explorer -b my-bucket -k KEY -s SECRET -r ap-southeast-2
```

---

## 📖 Usage

### Command Line Options

| Option | Short | Default | Description |
|--------|-------|---------|-------------|
| `--access-key` | `-k` | env var | AWS Access Key ID |
| `--secret-key` | `-s` | env var | AWS Secret Access Key |
| `--region` | `-r` | us-east-1 | AWS Region |
| `--bucket` | `-b` | - | S3 Bucket name (required) |
| `--download-dir` | `-d` | ~/Downloads/s3-explorer | Download directory |
| `--max-results` | `-m` | 50 | Max search results |
| `--ext` | `-e` | - | Filter by extensions (pdf,xlsx) |
| `--profile` | `-p` | - | Load saved profile |
| `--quiet` | `-q` | false | Minimal output mode |

### Examples

#### Example 1: Basic Navigation
```bash
python -m s3_explorer -k KEY -s SECRET -r ap-southeast-2 -b my-bucket
```

#### Example 2: Filter by Extension
```bash
# Only show PDF and Excel files
python -m s3_explorer -k KEY -s SECRET -r ap-southeast-2 -b my-bucket -e pdf,xlsx
```

#### Example 3: Custom Download Location
```bash
python -m s3_explorer -k KEY -s SECRET -r ap-southeast-2 -b my-bucket -d ~/Desktop/downloads
```

#### Example 4: Limited Results
```bash
# Show only 10 results
python -m s3_explorer -k KEY -s SECRET -r ap-southeast-2 -b my-bucket -m 10
```

---

## ⌨️ Commands

### Navigation

| Key | Action |
|-----|--------|
| `↑` / `k` | Move selection up |
| `↓` / `j` | Move selection down |
| `Enter` | Open folder / Download file |
| `o` / `l` | Open selected item |
| `h` | Go to bucket root (home) |
| `..` | Go to parent directory |

### Search

| Key | Action |
|-----|--------|
| `/` | Open search mode |
| `Esc` | Cancel search |
| `Enter` | Select search result |
| `↑` / `↓` | Navigate results |

### Actions

| Key | Action |
|-----|--------|
| `d` | Download selected file |
| `r` | Refresh current directory |
| `?` | Show help |

### Quit

| Key | Action |
|-----|--------|
| `q` | Quit S3 Explorer |
| `Ctrl+C` | Force quit |

---

## ⚙️ Configuration

### Environment Variables

S3 Explorer automatically reads these environment variables:

```bash
# Required for AWS authentication
AWS_ACCESS_KEY_ID=your-access-key
AWS_SECRET_ACCESS_KEY=your-secret-key
AWS_DEFAULT_REGION=us-east-1

# Optional: Custom download location (Linux)
XDG_DOWNLOAD_DIR=~/Downloads
```

### Configuration Files

Configuration is stored in `~/.config/s3-explorer/`:

```
~/.config/s3-explorer/
├── config.json      # General settings
├── profiles.json    # Saved credential profiles
└── recent.json      # Recently accessed buckets
```

### Saving Profiles

Profiles can be saved manually by editing `~/.config/s3-explorer/profiles.json`:

```json
{
  "work": {
    "access_key": "AKIA...",
    "secret_key": "xxx",
    "region": "us-east-1",
    "bucket": "work-bucket"
  },
  "personal": {
    "access_key": "AKIA...",
    "secret_key": "xxx",
    "region": "ap-southeast-2",
    "bucket": "personal-bucket"
  }
}
```

### Loading a Profile

```bash
python -m s3_explorer --profile work
```

---

## 🔍 Search Examples

### Search by Filename
```
Type: reports
Results:
  - reports/2024/january.pdf
  - reports/2024/february.pdf
  - reports/summary.xlsx
```

### Search by Folder Path
```
Type: documents/invoices
Results:
  - documents/invoices/2024/inv-001.pdf
  - documents/invoices/2024/inv-002.pdf
```

### Fuzzy Search (Handles Typos)
```
Type: qick-start
Results: (finds "quick-start.md")
  - docs/quick-start.md
  - guides/quick-start.pdf
```

### Extension Filter
```
Command: python -m s3_explorer -e mp4,avi
Search: vacation
Results:
  - videos/vacation-2024.mp4
  - videos/vacation-2023.mp4
```

---

## 📁 Download Behavior

### Download Location

Files are downloaded to:
- **macOS**: `~/Downloads/s3-explorer/`
- **Linux**: `~/Downloads/s3-explorer/` (or `$XDG_DOWNLOAD_DIR/s3-explorer/`)
- **Windows**: `~/Downloads/s3-explorer/`

### Handling Duplicate Filenames

If a file with the same name already exists, S3 Explorer adds a timestamp:
```
original: report.pdf
downloaded: report_20240514_153022.pdf
```

### Download Progress

Large files show a progress bar:
```
Downloading: large-video.mp4
Size: 150.5 MB
Progress: ████████████░░░░░░ 65%
```

---

## ❓ FAQ

### Q: How do I find my AWS credentials?

1. Log in to AWS Console: https://console.aws.amazon.com/
2. Go to IAM → Users → (your user)
3. Click "Security credentials" tab
4. Create or copy Access Key

### Q: Can I use AWS profiles instead of keys?

Currently, S3 Explorer requires access keys. Support for AWS profiles is planned.

### Q: How do I quit from search mode?

Press `Esc` to cancel search and return to directory view.

### Q: Where are downloaded files saved?

By default: `~/Downloads/s3-explorer/`. Use `--download-dir` to change.

### Q: How do I search for files in subfolders?

Use the `/` key to open search, then type your query. It searches recursively.

### Q: Can I download multiple files?

Currently, one file at a time. Batch download is planned.

### Q: What if my bucket has thousands of files?

S3 Explorer uses pagination and result limits. Use search to find specific files quickly.

---

## 🔧 Troubleshooting

### Error: "InvalidAccessKeyId"

Your Access Key ID is incorrect or expired. Get new credentials from AWS Console.

### Error: "SignatureDoesNotMatch"

Your Secret Access Key is incorrect. Verify your credentials.

### Error: "Bucket does not exist"

- Check bucket name spelling
- Ensure bucket exists in the specified region
- Verify you have permissions to access the bucket

### Error: "Connection reset by peer"

- Check your internet connection
- AWS might be experiencing issues
- Try again in a few moments

### Error: "No module named 's3_explorer'"

Make sure you're in the correct directory and virtual environment is activated:
```bash
cd /home/saravananravi/Documents/s3-explorer
source .venv/bin/activate
python -m s3_explorer --help
```

### Slow Performance

- Use `--max-results` to limit results (e.g., `-m 10`)
- Use extension filter (`-e pdf`) to narrow search
- Check your network connection speed

---

## 🛠️ Development

### Project Structure

```
s3-explorer/
├── s3_explorer/
│   ├── __init__.py        # Package init
│   ├── __main__.py        # Entry point
│   ├── main.py            # CLI argument parsing
│   ├── client.py          # S3 boto3 wrapper
│   ├── search.py          # Fuzzy search engine
│   ├── ui.py              # Interactive TUI
│   ├── download.py        # Download manager
│   └── config.py          # Configuration management
├── pyproject.toml         # Package configuration
├── requirements.txt      # Dependencies
├── README.md              # This file
└── .venv/                 # Virtual environment
```

### Running Tests

```bash
source .venv/bin/activate
pytest tests/
```

### Building Package

```bash
source .venv/bin/activate
uv pip install build
python -m build
```

---

## 📝 License

MIT License - see LICENSE file for details.

---

## 🤝 Contributing

Contributions welcome! Please read the contribution guidelines first.

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Run tests
5. Submit a pull request

---

## 📧 Support

If you encounter issues:
1. Check the [Troubleshooting](#troubleshooting) section
2. Review existing issues on GitHub
3. Create a new issue with:
   - Your OS and Python version
   - Steps to reproduce
   - Error messages
   - Expected vs actual behavior

---

## 🗺️ Roadmap

### Planned Features
- [ ] Batch file downloads
- [ ] AWS Profile support
- [ ] Upload files to S3
- [ ] Delete files
- [ ] Copy/move between buckets
- [ ] File preview (images, text)
- [ ] Tab completion for paths
- [ ] Config file editing command
- [ ] Windows terminal support improvements

---

**Made with ❤️ for AWS users**

*Last updated: 2025-05-14*