# Contributing to Python Developer Toolkit

Thank you for contributing! We welcome genuine improvements, bug fixes, tests, and documentation updates.

## Development Setup

1. Fork the repository and clone your fork.
2. Create a virtual environment and install dev dependencies:
   ```bash
   python -m venv .venv
   pip install -e ".[dev]"
   ```
3. Run the test suite:
   ```bash
   python -m unittest discover -s tests -v
   ```

## Pull Request Workflow

1. Create a descriptive feature branch from `main` (e.g., `feat/my-feature`, `fix/bug-name`, or `docs/clarify-usage`).
2. Keep changes focused, readable, and covered by unit tests.
3. Verify all tests pass locally and that CLI smoke tests work.
4. Open a pull request describing the motivation, changes, and verification steps.

## Co-Authoring Commits

When pairing with another developer, credit them genuinely with a git trailer on the commit message:

```text
Co-authored-by: Collaborator Name <collaborator@example.com>
```

## Good First Issues

Ideas for collaborative contributions:
- Add unit tests for edge cases (e.g., Unicode CSV files, empty JSON arrays).
- Expand `units.py` with data storage, speed, or time conversions.
- Add shell completion notes or PowerShell/macOS troubleshooting examples to `README.md`.
