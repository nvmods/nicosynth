#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
g++ -std=c++17 -Wall -Wextra -Werror -pedantic test_runtime.cpp -o "$tmp/runtime"
g++ -std=c++17 -Wall -Wextra -Werror -pedantic trace.cpp -o "$tmp/trace"
g++ -std=c++17 -Wall -Wextra -Werror -pedantic -I pwm_stubs test_pwm_cv.cpp -o "$tmp/pwm"
"$tmp/runtime"
"$tmp/pwm"
node parity.js "$tmp/trace"
