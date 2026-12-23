#!/bin/bash
source "$(dirname "$0")/base.sh"
cd "$W"
sha256sum raw/stats/* reports/W47_Tables.md >raw/statistics.sha256
bash src/analysis47.sh
sha256sum -c raw/statistics.sha256
