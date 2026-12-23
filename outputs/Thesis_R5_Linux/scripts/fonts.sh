#!/usr/bin/env bash
set -eu
mkdir -p build tmp logs results
python3 scripts/font_config.py "${USTB_MODE:-auto}"
export FONTCONFIG_FILE="$PWD/build/fontconfig.xml"
export MPLCONFIGDIR="$PWD/tmp/mpl-${USTB_MODE:-auto}"
export USTB_PLOT_MODE=$(python3 -c 'import json;print(json.load(open("build/font-list.json"))["effective"])')
