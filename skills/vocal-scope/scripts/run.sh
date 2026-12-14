#!/bin/sh
# Use the project interpreter first. Preserve paths relative to the caller.
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
export PYTHONDONTWRITEBYTECODE=1
cmd=${1:-help}
case "$cmd" in
    series)
        shift
        if [ "${1:-}" = "--help" ]; then
            echo 'Usage: sh scripts/run.sh series issue.json output-root'
            exit 0
        fi
        [ "$(uname -s)" = Darwin ] || { echo 'Series covers require macOS and AppKit.' >&2; exit 1; }
        command -v swift >/dev/null 2>&1 || { echo 'Mac Swift tools required for the series typesetter.' >&2; exit 1; }
        exec swift -module-cache-path "${TMPDIR:-/tmp}/vocal-scope-swift-cache-$(id -u)" "$here/series.swift" "$@"
        ;;
    demo) modules='import numpy' ;;
    measure|verify) modules='import scipy,numpy' ;;
    render|midi) modules='import scipy,numpy,cv2,PIL' ;;
    *) echo 'Usage: sh scripts/run.sh demo|measure|render|midi|verify|series --help'; exit 2 ;;
esac
shift
py="${VOCAL_SCOPE_PYTHON:-python3}"
"$py" -c "$modules" || { echo 'Install requirements.txt in your active environment or set VOCAL_SCOPE_PYTHON to its Python executable.' >&2; exit 1; }
exec "$py" "$here/$cmd.py" "$@"
