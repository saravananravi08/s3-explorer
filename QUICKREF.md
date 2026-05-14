# S3 Explorer Quick Reference

## Quick Start

```bash
# Activate and run
cd ~/Documents/s3-explorer
source .venv/bin/activate
python -m s3_explorer -k KEY -s SECRET -r REGION -b BUCKET

# Or use the script
./run.sh -k KEY -s SECRET -r REGION -b BUCKET
```

## Keyboard Shortcuts

```
┌─────────────────────────────────────────────────────────────────┐
│ NAVIGATION                                                        │
├─────────────────────────────────────────────────────────────────┤
│ ↑ / k          Move selection up                                 │
│ ↓ / j          Move selection down                               │
│ Enter          Open folder / Download file                      │
│ o / l          Open selected item                                │
│ h              Go to bucket root                                 │
│ ..             Go to parent directory                             │
├─────────────────────────────────────────────────────────────────┤
│ SEARCH                                                           │
├─────────────────────────────────────────────────────────────────┤
│ /               Open search mode                                 │
│ Esc             Cancel search                                    │
│ ↑ / ↓           Navigate search results                          │
│ Enter           Select search result                             │
├─────────────────────────────────────────────────────────────────┤
│ ACTIONS                                                          │
├─────────────────────────────────────────────────────────────────┤
│ d               Download selected file                           │
│ r               Refresh directory listing                        │
│ ?               Show this help                                   │
├─────────────────────────────────────────────────────────────────┤
│ QUIT                                                             │
├─────────────────────────────────────────────────────────────────┤
│ q               Quit                                             │
│ Ctrl+C          Force quit                                       │
└─────────────────────────────────────────────────────────────────┘
```

## Command Line Options

```
-k, --access-key     AWS Access Key ID
-s, --secret-key     AWS Secret Access Key
-r, --region         AWS Region (default: us-east-1)
-b, --bucket         S3 Bucket name (required)
-d, --download-dir   Download directory
-m, --max-results    Max search results (default: 50)
-e, --ext            Filter by extension (e.g., pdf,xlsx)
-p, --profile        Load saved profile
-q, --quiet          Minimal output mode
```

## Common Use Cases

```bash
# Basic usage
python -m s3_explorer -k KEY -s SECRET -r us-east-1 -b my-bucket

# Filter by file type
python -m s3_explorer -k KEY -s SECRET -r us-east-1 -b my-bucket -e pdf,xlsx

# Custom download location
python -m s3_explorer -k KEY -s SECRET -r us-east-1 -b my-bucket -d ~/Desktop/downloads

# Limit search results
python -m s3_explorer -k KEY -s SECRET -r us-east-1 -b my-bucket -m 10

# Quiet mode
python -m s3_explorer -k KEY -s SECRET -r us-east-1 -b my-bucket -q
```

## Environment Variables

```bash
export AWS_ACCESS_KEY_ID=your-key
export AWS_SECRET_ACCESS_KEY=your-secret
export AWS_DEFAULT_REGION=us-east-1
```

## Download Location

```
macOS:  ~/Downloads/s3-explorer/
Linux:  ~/Downloads/s3-explorer/
Windows: ~/Downloads/s3-explorer/
```

## Troubleshooting

```
# Module not found error
source .venv/bin/activate
pip install -r requirements.txt

# Connection errors
- Check your internet connection
- Verify AWS credentials
- Check if bucket exists in the region

# Performance issues
- Use extension filter (-e pdf)
- Reduce max-results (-m 10)
```

## File Structure

```
s3-explorer/
├── s3_explorer/          # Main package
│   ├── main.py           # Entry point
│   ├── client.py         # S3 client
│   ├── search.py         # Search engine
│   ├── ui.py             # UI handler
│   ├── download.py       # Download manager
│   └── config.py         # Config manager
├── .venv/                # Virtual environment
├── run.sh                # Quick start script
├── requirements.txt      # Dependencies
└── README.md             # Full documentation
```

---
*Keep this card handy for quick reference*