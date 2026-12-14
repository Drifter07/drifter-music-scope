#!/bin/sh
set -eu
export PYTHONDONTWRITEBYTECODE=1
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
py=${VOCAL_SCOPE_PYTHON:-python3}
"$py" -c 'import sys,numpy,scipy; assert sys.version_info >= (3,10)' || {
    echo 'Use Python 3.10+ with requirements.txt installed. Set VOCAL_SCOPE_PYTHON to its path.' >&2
    exit 1
}
exec "$py" "$here/report.py" "$@"
