#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
bash -n bin/omp-mobile
env -u OMP_MOBILE_PORT node tests/plugin.mjs
node tests/test_phone_output.mjs
node tests/test_file_gate.mjs
node tests/test_tensor_turn.mjs
node tests/test_tool_help.mjs
node tests/test_recovery.mjs
node tests/test_verified_read.mjs
node tests/test_daily.mjs
node tests/test_conversation.mjs
node tests/test_pictures.mjs
node tests/test_switches.mjs
node tests/test_files.mjs
node tests/test_native.mjs
node tests/test_daily_model.mjs
node tests/test_phone_checks.mjs
node tests/test_hex.mjs
PYTHONPATH=runtime python3 -B -m unittest discover -s tests
node tests/readings.mjs
