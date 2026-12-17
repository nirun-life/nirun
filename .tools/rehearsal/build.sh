#!/usr/bin/env bash
# build.sh <17.0|18.0|19.0> [docker build options]
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
version=${1:?usage: build.sh <17.0|18.0|19.0> [docker build options]}
shift
args=()
while IFS= read -r line; do
    args+=(--build-arg "${line%% #*}")
done < <(grep -vE '^(#|$)' "$here/$version.env")
docker build "${args[@]}" -t "nirun-rehearsal:$version" "$@" "$here"
