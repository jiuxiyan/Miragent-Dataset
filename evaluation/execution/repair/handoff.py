#!/usr/bin/env python3
"""Compatibility entry point for fr-7 handoff."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'realworld'))
from rw119.cli import main
from rw119.handoff import audit, changed_cases, prepare_envelope


if __name__ == '__main__':
    main('fr-7', ['handoff', *sys.argv[1:]])
