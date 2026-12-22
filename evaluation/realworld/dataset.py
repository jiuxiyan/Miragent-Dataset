#!/usr/bin/env python3
"""Real-world 119, default fr-8."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rw119.cli import default_main
from rw119.semantic.scoring import Round


if __name__ == '__main__':
    default_main()
