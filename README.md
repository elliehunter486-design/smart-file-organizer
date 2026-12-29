# Smart File Organizer

An intermediate-level Python automation project that organizes messy folders by file type, detects duplicate files, supports dry-run previews, and writes an audit log.

## Features

- Organize files into configurable categories (images, documents, audio, video, archives, code, and other).
- Preview changes safely with `--dry-run` (default behavior).
- Detect duplicates using SHA-256 hashes.
- Avoid overwriting files by generating collision-safe destination names.
- Exclude folders and file patterns.
- Export an audit report as CSV.
- Cross-platform: Windows, macOS, and Linux.
- Unit tests using Python's standard library.

## Requirements

- Python 3.10+
- No third-party dependencies

## Quick start

```bash
# 1. Create and activate a virtual environment (optional but recommended)
python -m venv .venv

# Windows PowerShell
.venv\Scripts\Activate.ps1

# macOS / Linux
source .venv/bin/activate

# 2. Preview organization (safe; does not move files)
python -m file_organizer --source ./sample_files --dry-run

# 3. Apply the organization
python -m file_organizer --source ./sample_files --apply

# 4. Scan for duplicate files
python -m file_organizer --source ./sample_files --duplicates

# 5. Export an audit report
python -m file_organizer --source ./sample_files --dry-run --report report.csv
```

> Tip: Start with `--dry-run`. Use `--apply` only after reviewing the preview. The tool never deletes files.

## Configuration

The default rules live in `config/categories.json`. You can supply your own JSON configuration:

```bash
python -m file_organizer --source ~/Downloads --config config/categories.json --dry-run
```

Example:
```json
{
  "Images": [".png", ".jpg", ".jpeg", ".gif", ".webp"],
  "Documents": [".pdf", ".docx", ".txt", ".md"],
  "Spreadsheets": [".csv", ".xlsx", ".xls"],
  "Archives": [".zip", ".tar", ".gz", ".7z"]
}
```

Extensions are case-insensitive. Files that do not match a category go into `Other`.

## CLI options

| Option | Description |
|---|---|
| `--source PATH` | Folder to scan (required) |
| `--config PATH` | JSON category configuration |
| `--dry-run` | Preview changes without moving files (default) |
| `--apply` | Actually move files into category folders |
| `--duplicates` | Print groups of files with identical SHA-256 hashes |
| `--report PATH` | Write planned or completed actions to CSV |
| `--exclude NAME` | Exclude a directory name; can be repeated |
| `--verbose` | Enable debug logging |

## Example output

```text
Scanning: /home/user/Downloads
Mode: DRY RUN
MOVE  invoice.pdf -> Documents/invoice.pdf
MOVE  holiday.jpg -> Images/holiday.jpg
No duplicate files found.
```

## Project structure

```text
smart-file-organizer/
├── config/
│   └── categories.json
├── file_organizer/
│   ├── __init__.py
│   ├── __main__.py
│   ├── cli.py
│   ├── organizer.py
│   └── reporting.py
├── sample_files/
│   └── README.md
├── tests/
│   ├── __init__.py
│   └── test_organizer.py
├── .gitignore
├── LICENSE
├── pyproject.toml
└── README.md
```

## Run tests

```bash
python -m unittest discover -s tests -v
```

## Safety notes

- Dry-run is the default.
- The program only moves files; it does not delete them.
- Files already inside category folders are skipped to avoid repeatedly nesting folders.
- Duplicate detection is read-only.
- Review the source path before using `--apply`, especially with broad folders such as your home directory.

## Suggested GitHub repository description

`A safe, configurable Python CLI that automatically organizes files, detects duplicates, and generates audit reports.`

## Suggested topics

`python`, `automation`, `cli`, `file-organizer`, `duplicate-detection`, `hashlib`, `unittest`
