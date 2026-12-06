#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 generateurs/gen_csv.py
python3 generateurs/gen_firmware.py
python3 generateurs/boards.py
python3 generateurs/bom_rc1.py
python3 tests/test_hardware_rc1.py
python3 generateurs/audit.py
