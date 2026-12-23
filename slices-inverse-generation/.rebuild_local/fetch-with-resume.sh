#!/usr/bin/env bash
# Run the frozen fetch entry while resuming the same GitHub release bytes from a prior run.
set -euo pipefail
[[ $# == 2 ]] || { printf 'Usage: %s <prior-fetch-directory> <new-fetch-directory>\n' "$0" >&2; exit 2; }
repo=$(CDPATH= cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
source "$repo/.rebuild_local/activate-cpu.sh"
export MATTERGPT_PRIOR_FETCH
MATTERGPT_PRIOR_FETCH=$(CDPATH= cd -- "$1" && pwd)
export MATTERGPT_REAL_GH
MATTERGPT_REAL_GH=$(type -P gh)
export MATTERGPT_RESUME_HELPER="$repo/.rebuild_local/resume-github-release.py"
export MATTERGPT_ARIA="$(dirname -- "$repo")/work/aria2-bootstrap/tool/usr"
export LD_LIBRARY_PATH="$MATTERGPT_ARIA/lib/x86_64-linux-gnu:$LD_LIBRARY_PATH"
export GH_PROMPT_DISABLED=1 GIT_TERMINAL_PROMPT=0

gh() {
    if [[ $# == 7 && "$1 $2" == 'release download' && "$4 $5 $6" == '--repo du17183/slices-inverse-generation --dir' ]]; then
        local area
        case "$3" in
            p115-mle-weights-v1) area=weights ;;
            p115-public-archive-v1) area=evidence ;;
            *) "$MATTERGPT_REAL_GH" "$@"; return ;;
        esac
        if [[ -d "$MATTERGPT_PRIOR_FETCH/assets/$area" ]]; then
            cp -a --reflink=auto "$MATTERGPT_PRIOR_FETCH/assets/$area/." "$7/"
        fi
        /usr/bin/python3 -B "$MATTERGPT_RESUME_HELPER" "$5" "$3" "$7" "$7/../$3-api-metadata.json" \
            --aria2 "$MATTERGPT_ARIA/bin/aria2c" --jobs 3 --connections 6
    else
        "$MATTERGPT_REAL_GH" "$@"
    fi
}
export -f gh
bash "$repo/scripts/rebuild_new_server.sh" fetch "$2"
