#!/usr/bin/env bash
set -euo pipefail
cc --version | head -n 1
cc -O3 -fPIC -shared -fno-fast-math -fno-builtin-pow -ffp-contract=off src/batch_reduce.c -lm -o build/batch_reduce.so
