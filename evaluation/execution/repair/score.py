#!/usr/bin/env python3
"""Compatibility entry point for fr-7."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'realworld'))
from rw119.cli import main
from rw119.score import ACTIVE, fr, fr7, input_bytes, plan, read_json, save, score, submit, suite


if __name__ == '__main__':
    main('fr-7')
