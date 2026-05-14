#!/bin/bash
# S3 Explorer - Quick Start Script
# Usage: ./run.sh -k KEY -s SECRET -r REGION -b BUCKET

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="$SCRIPT_DIR/.venv"

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check if virtual environment exists
if [ ! -d "$VENV_DIR" ]; then
    echo -e "${YELLOW}Virtual environment not found. Creating...${NC}"
    cd "$SCRIPT_DIR"
    uv venv .venv
fi

# Activate virtual environment
source "$VENV_DIR/bin/activate"

# Check dependencies
if ! python -c "import boto3" 2>/dev/null; then
    echo -e "${YELLOW}Installing dependencies...${NC}"
    uv pip install -r requirements.txt
fi

# Run s3-explorer with all arguments passed
cd "$SCRIPT_DIR"
python -m s3_explorer "$@"