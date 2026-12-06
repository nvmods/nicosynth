#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
BUILD="${TMPDIR:-/tmp}/synthe_v441_tests"
rm -rf "$BUILD" && mkdir -p "$BUILD"
CXX="${CXX:-g++}"
FLAGS=(-std=c++17 -O2 -Wall -Wextra -Werror)
"$CXX" "${FLAGS[@]}" -I"$ROOT/looper_rp2350/src" "$ROOT/tests/test_loop_engine.cpp" "$ROOT/looper_rp2350/src/loop_engine.cpp" -o "$BUILD/loop"
"$BUILD/loop"
"$CXX" "${FLAGS[@]}" -I"$ROOT/firmware/main" "$ROOT/tests/test_cvio_math.cpp" -o "$BUILD/cvio"
"$BUILD/cvio"
"$CXX" "${FLAGS[@]}" -I"$ROOT/looper_rp2350/src" "$ROOT/looper_rp2350/src/main.cpp" "$ROOT/looper_rp2350/src/loop_engine.cpp" "$ROOT/looper_rp2350/src/link.cpp" "$ROOT/looper_rp2350/src/display.cpp" -o "$BUILD/looper_host"
"$BUILD/looper_host"
python3 "$ROOT/tests/test_patch_matrix_model.py"
python3 "$ROOT/tests/test_drum_rhythm_model.py"
python3 "$ROOT/tests/test_launchpad_integration.py"
echo "Tous les tests V4.4.2 passent."
