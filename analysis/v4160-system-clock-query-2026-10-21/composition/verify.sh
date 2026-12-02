#!/bin/sh
set -eu
exec "${PYTHON:-python3}" -B "$(dirname "$0")/build-host.py" "$@"
