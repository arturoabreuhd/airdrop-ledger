#!/usr/bin/env bash
# Every offline check: data and generated text (--check), then the tests, which include the README commands
# repeated in a fresh copy of the tracked files and a new virtual environment.
set -euo pipefail
cd "$(dirname "$0")"
python3 scripts/build_tables.py --check
python3 -m unittest discover -s tests
echo PASS
