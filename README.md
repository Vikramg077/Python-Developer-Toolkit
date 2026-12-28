# Python Developer Toolkit

A clean, modular command-line toolkit written in Python featuring everyday utilities for developers: password generation, QR code creation, JSON formatting, unit conversion, safe file organization, and CSV data analysis.

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)

## Features

- **Password Generator (`password`)** — Cryptographically secure passwords via Python's `secrets` module with class controls and ambiguous-character filtering.
- **QR Code Generator (`qr`)** — Renders ASCII QR codes directly in the terminal or exports pure-Python SVG (plus optional PNG via Pillow).
- **JSON Formatter (`json`)** — Validates, pretty-prints, sorts keys, and minifies JSON from files or `stdin` with line/column error locations.
- **Unit Converter (`convert`)** — Converts length, weight, temperature, data (SI, base-1000), speed, and time units accurately, including absolute-zero validation.
- **File Organizer (`organize`)** — Groups top-level files into category folders with **dry-run mode enabled by default** and collision-safe renaming.
- **CSV Data Analyzer (`csv`)** — Reports row counts, missing/unique values, top categories, and numeric summary stats (`min`, `max`, `mean`, `median`, `stdev`).

## Installation

### Prerequisites

- Python **3.10 or newer**
- `pip`

### Local Setup

```bash
git clone https://github.com/Vikramg077/Python-Developer-Toolkit.git
cd Python-Developer-Toolkit
python -m venv .venv
```

Activate the virtual environment:

- **Windows (PowerShell):** `.venv\Scripts\Activate.ps1`
  - If script execution is blocked for the current session, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` first.
- **macOS / Linux:** `source .venv/bin/activate`

Install the package:

```bash
pip install -e .
```

Optional extras:

```bash
# Enable PNG output for QR codes
pip install -e ".[png]"

# Development and testing tools
pip install -e ".[dev]"
```

## Usage Examples

You can run commands with `pytoolkit` or `python -m toolkit`.

### Password & Passphrase Generator

```bash
pytoolkit password --length 20 --count 3 --exclude-ambiguous --show-strength
pytoolkit password --length 12 --no-symbols
pytoolkit password --passphrase --words 5 --capitalize --show-strength
"example-password" | pytoolkit password --check-stdin
```

> **Note on entropy:** Random passwords report character-pool entropy (`length * log2(pool)`), while generated passphrases report true wordlist entropy (`words * log2(128)`, plus `log2(90)` with the trailing 2-digit number). Use `--words 8` or higher for strong passphrases.

### QR Code Generator

```bash
# Terminal ASCII output
pytoolkit qr "https://github.com/Vikramg077"

# Pure-Python SVG export
pytoolkit qr "https://github.com/Vikramg077/Python-Developer-Toolkit" -o toolkit.svg

# PNG export (requires Pillow extra)
pytoolkit qr "Hello World" -o hello.png -e H
```

### JSON Formatter

```bash
echo '{"b":1,"a":[2,3]}' | pytoolkit json --sort-keys
pytoolkit json payload.json --compact -o payload.min.json
pytoolkit json payload.json --check
```

### Unit Converter

```bash
pytoolkit convert 100 c f
pytoolkit convert 5 mi km
pytoolkit convert 72 kg lb
pytoolkit convert --list
```

### File Organizer (Dry-Run by Default)

```bash
# Preview planned moves without touching files
pytoolkit organize ./Downloads

# Apply the moves (writes .pytoolkit-manifest.json for safe rollback)
pytoolkit organize ./Downloads --apply

# Undo a previous run using its manifest
pytoolkit organize --undo ./Downloads/.pytoolkit-manifest.json
```

### CSV Data Analyzer

```bash
pytoolkit csv examples/sample.csv
pytoolkit csv examples/sample.csv --where department=Engineering --format markdown
pytoolkit csv examples/sample.csv --where name~=a --format json

# macOS / Linux (bash/zsh)
pytoolkit csv data.tsv --delimiter $'\t'

# Windows (PowerShell)
pytoolkit csv data.tsv --delimiter "`t"
```

## Running Tests

```bash
python -m unittest discover -s tests -v
```

## Project Structure

```text
Python-Developer-Toolkit/
├── .github/workflows/ci.yml   # GitHub Actions CI matrix (Python 3.11–3.13)
├── examples/sample.csv        # Sample dataset for quick testing
├── tests/test_toolkit.py      # Automated unittest suite
├── toolkit/
│   ├── cli.py                 # argparse entry point (`pytoolkit`)
│   ├── csv_analyzer.py        # CSV summary statistics analyzer
│   ├── json_tool.py           # JSON validator/formatter/minifier
│   ├── organizer.py           # Dry-run-first file organizer
│   ├── password.py            # CSPRNG password generator
│   ├── qr.py                  # ASCII/SVG/PNG QR code generator
│   └── units.py               # Unit converter (length/weight/temperature/data/speed/time)
├── CONTRIBUTING.md
├── LICENSE
├── pyproject.toml
└── requirements.txt
```

## Contributing

Contributions, bug reports, and feature ideas are welcome! Please read [CONTRIBUTING.md](CONTRIBUTING.md) before opening a pull request.

## License

Licensed under the [MIT License](LICENSE).
