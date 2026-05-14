# Contributing to S3 Explorer

Thank you for your interest in contributing to S3 Explorer! 🎉

## Table of Contents

- [Code of Conduct](#code-of-conduct)
- [Getting Started](#getting-started)
- [Development Setup](#development-setup)
- [Making Changes](#making-changes)
- [Submitting Changes](#submitting-changes)
- [Coding Standards](#coding-standards)
- [Reporting Bugs](#reporting-bugs)
- [Suggesting Features](#suggesting-features)

---

## Code of Conduct

Please be respectful and constructive in all interactions. We follow the [Contributor Covenant](https://www.contributor-covenant.org/) code of conduct.

---

## Getting Started

1. Fork the repository
2. Clone your fork:
   ```bash
   git clone https://github.com/YOUR_USERNAME/s3-explorer.git
   cd s3-explorer
   ```
3. Add the original repo as upstream:
   ```bash
   git remote add upstream https://github.com/original/s3-explorer.git
   ```

---

## Development Setup

### Prerequisites

- Python 3.8+
- uv (recommended) or pip
- Git

### Setup Steps

```bash
# Create virtual environment
uv venv .venv
source .venv/bin/activate

# Install dependencies
uv pip install -r requirements.txt

# Install dev dependencies
uv pip install -r requirements-dev.txt  # if exists

# Verify installation
python -m s3_explorer --help
```

---

## Making Changes

### 1. Create a Branch

```bash
# Create a feature branch
git checkout -b feature/your-feature-name

# Or a bugfix branch
git checkout -b fix/issue-description
```

### 2. Make Your Changes

- Write clean, well-documented code
- Follow the coding standards below
- Add tests for new functionality
- Update documentation as needed

### 3. Test Your Changes

```bash
# Run all tests
pytest

# Run specific test file
pytest tests/test_client.py

# Run with coverage
pytest --cov=s3_explorer
```

### 4. Commit Your Changes

```bash
# Stage changes
git add .

# Commit with clear message
git commit -m "feat: add batch download support

- Add batch download command
- Implement file queue management
- Add progress tracking for multiple files
- Update documentation

Closes #45"
```

---

## Submitting Changes

### Pull Request Process

1. **Update your branch**
   ```bash
   git checkout main
   git pull upstream main
   git checkout feature/your-feature
   git rebase main
   ```

2. **Push to your fork**
   ```bash
   git push origin feature/your-feature
   ```

3. **Create Pull Request**
   - Go to GitHub and click "New Pull Request"
   - Select `main` as base branch
   - Fill in the PR template
   - Link any related issues

4. **PR Description Template**
   ```markdown
   ## Description
   Brief description of what this PR does.

   ## Type of Change
   - [ ] Bug fix
   - [ ] New feature
   - [ ] Breaking change
   - [ ] Documentation update

   ## Testing
   Describe how you tested this change.

   ## Checklist
   - [ ] Code follows the style guidelines
   - [ ] Self-review completed
   - [ ] Tests added/updated
   - [ ] Documentation updated
   - [ ] No breaking changes (or documented)
   ```

---

## Coding Standards

### Python Style

- Follow [PEP 8](https://pep8.org/)
- Use type hints where applicable
- Write docstrings for all public functions
- Maximum line length: 100 characters

### Example

```python
from typing import List, Optional


def search_objects(
    bucket: str,
    query: str,
    max_results: int = 50,
    extensions: Optional[List[str]] = None
) -> List[dict]:
    """
    Search for objects in an S3 bucket.

    Args:
        bucket: Name of the S3 bucket
        query: Search query string
        max_results: Maximum number of results to return
        extensions: Optional list of file extensions to filter

    Returns:
        List of matching objects with key, size, and score

    Raises:
        ClientError: If S3 operation fails
    """
    # Implementation
    pass
```

### File Organization

```
s3_explorer/
├── __init__.py          # Package exports only
├── main.py              # Entry point, CLI parsing
├── client.py            # S3 client wrapper
├── search.py            # Search logic
├── ui.py                # UI components
├── download.py          # Download logic
└── config.py           # Configuration
```

### Error Handling

- Use specific exceptions
- Log errors appropriately
- Provide helpful error messages

```python
try:
    s3_client.list_objects(bucket)
except ClientError as e:
    logger.error(f"Failed to list objects: {e}")
    raise S3ExplorerError(f"Cannot access bucket '{bucket}': {e}") from e
```

---

## Reporting Bugs

### Before Submitting a Bug Report

1. Check existing issues
2. Verify the bug is reproducible
3. Check if it works on a fresh install

### Bug Report Template

```markdown
## Bug Description
Clear description of the bug.

## Steps to Reproduce
1. Run command '...'
2. Navigate to '...'
3. See error

## Expected Behavior
What should happen.

## Actual Behavior
What actually happens.

## Environment
- OS: [e.g., macOS 14.0]
- Python: [e.g., 3.11.5]
- S3 Explorer: [e.g., 1.0.0]

## Error Log
```
Paste error here
```

## Possible Cause
Any guesses about the cause.
```

---

## Suggesting Features

### Feature Request Template

```markdown
## Feature Summary
Brief description of the feature.

## Use Case
Who would use this and why?

## Proposed Solution
How should it work?

## Alternatives Considered
Other approaches you've considered.

## Additional Context
Screenshots, mockups, or examples.
```

---

## Questions?

Feel free to:
- Open an issue for questions
- Join the discussion
- Check the README for usage help

---

Thank you for contributing! 🚀