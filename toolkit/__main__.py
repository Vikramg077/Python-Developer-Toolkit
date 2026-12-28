"""Allow running the toolkit via `python -m toolkit`."""

import sys

from .cli import main

if __name__ == "__main__":
    sys.exit(main())
