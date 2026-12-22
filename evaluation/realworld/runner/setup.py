"""Prepare a standalone Real-world fr-8 runtime. Installs missing pinned rustup components."""
import argparse
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from runner.provision import setup
from rw119.common import check, mark, packed


def main():
    os.umask(0o077)
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--runtime', type=Path, required=True)
    p.add_argument('--offline', action='store_true', help='use local rustup tools and cached packages only')
    p.add_argument('--jobs', choices=range(1, 9), type=int, default=4)
    a = p.parse_args()
    check(not a.runtime.is_symlink(), 'redirected runtime')
    info = setup(a.runtime.resolve(), a.offline, a.jobs)
    sys.stdout.buffer.write(packed(dict(runtime=mark(info), packages=info['packages'], host=info['host'])))


if __name__ == '__main__':
    main()
