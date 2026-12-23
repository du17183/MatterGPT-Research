#!/usr/bin/env bash
set -euo pipefail
repo="$1"
release="$2"
base=f92be3542a98739ceadcb738fdd12737eea72977
head=$(git -C "$repo" rev-parse HEAD)
test "$(git -C "$repo" rev-parse HEAD^)" = "$base"
test "$(git -C "$repo" remote get-url origin)" = "https://github.com/du17183/slices-inverse-generation.git"
test "$(gh api repos/du17183/slices-inverse-generation/git/ref/heads/main --jq .object.sha)" = "$base"
export GIT_TERMINAL_PROMPT=0
if ! git -C "$repo" -c http.version=HTTP/1.1 -c credential.helper= -c 'credential.helper=!gh auth git-credential'     push origin HEAD:refs/heads/main >"$release/logs/github_push.log" 2>&1; then
    # Distinguish a broken transport from a push that succeeded but lost its acknowledgement.
    observed=$(gh api repos/du17183/slices-inverse-generation/git/ref/heads/main --jq .object.sha)
    if test "$observed" = "$base"; then
        git -C "$repo" -c credential.helper= -c 'credential.helper=!gh auth git-credential'             push origin HEAD:refs/heads/main >"$release/logs/github_push_second_transport.log" 2>&1
    else
        test "$observed" = "$head"
    fi
fi
python3 "$release/reproduction/verify_public.py" "$repo" "$head"
printf '%s\n' "$head" >"$release/logs/github_verified_commit.txt"
