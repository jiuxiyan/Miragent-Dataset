#!/usr/bin/env python3
"""Real-world 119, explicit fr-8."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rw119.cli import main
from rw119.semantic.scoring import Round


if __name__ == '__main__':
    main('fr-8')
