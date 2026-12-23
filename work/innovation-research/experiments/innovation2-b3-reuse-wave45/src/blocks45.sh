#!/bin/bash
source "$(dirname "$0")/base.sh"
cd "$W"
for spec in 'A1 0' 'A5 0' 'A5 1' 'A1 1'; do
    read -r arm block <<< "$spec"
    bash src/run45.sh isolated45.py "$arm" "$block"
done
