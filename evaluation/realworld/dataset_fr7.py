#!/usr/bin/env python3
"""Real-world 119, explicit frozen fr-7."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rw119.cli import main


if __name__ == '__main__':
    main('fr-7')
