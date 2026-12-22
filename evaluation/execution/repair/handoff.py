#!/usr/bin/env python3
"""Command defaults to fr-8. Original fr-7 Python imports retained for compatibility."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'realworld'))
from rw119.cli import default_main
from rw119.handoff import audit, changed_cases, prepare_envelope


if __name__ == '__main__':
    default_main(['handoff', *sys.argv[1:]])
