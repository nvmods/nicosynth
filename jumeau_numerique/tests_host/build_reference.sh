#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
FW="$HERE/../../firmware/main"
${CXX:-g++} -std=c++20 -O2 -I"$HERE/stubs" -I"$FW" "$HERE/native_reference.cpp" "$FW/sequencer.cpp" "$FW/graph_router.cpp" "$FW/patch_types.cpp" "$FW/switches.cpp" "$FW/performance_control.cpp" -o "${1:-/tmp/patchcore_rc4_ref}"
