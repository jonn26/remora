#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
build=$(mktemp -d)
gcc -std=c11 -Wall -Wextra -Werror -pedantic -O2 test.c -o "$build/test"
"$build/test"
