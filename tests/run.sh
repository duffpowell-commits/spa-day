#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
godot --headless --path . --script tests/run_tests.gd
godot --headless --path . --script tests/test_room.gd
python3 tests/test_backend.py -v
