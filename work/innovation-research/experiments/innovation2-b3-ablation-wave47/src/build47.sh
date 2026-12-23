#!/bin/bash
source "$(dirname "$0")/base.sh"
cd "$W"
flags=(-O3 -fPIC -shared -fno-fast-math -fno-builtin-pow -ffp-contract=off)
gcc "${flags[@]}" src/reverse_reduce.c -lm -o env/reverse_reduce.so
gcc "${flags[@]}" src/batch_reduce.c -lm -o env/forward_test.so
cmp env/forward_test.so env/strict/build/batch_reduce.so
sha256sum env/*.so env/strict/build/batch_reduce.so
