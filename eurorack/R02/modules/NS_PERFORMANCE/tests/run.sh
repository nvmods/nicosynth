#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
g++ -std=c++17 -Wall -Wextra -Werror -pedantic test_runtime.cpp -o "$tmp/runtime"
g++ -std=c++17 -Wall -Wextra -Werror -pedantic trace.cpp -o "$tmp/trace"
"$tmp/runtime"
node parity.js "$tmp/trace"
