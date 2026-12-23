#!/bin/bash
source "$(dirname "$0")/base.sh"
cd "$W"
for part in main_stats47 other_stats47 matched_stats47 verify47 qa47 tables47; do
    bash src/run45.sh "$part.py"
done
