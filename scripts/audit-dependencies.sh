#!/usr/bin/env bash
# Checks every package pinned in uv.lock for known vulnerabilities.
#
# uv writes the locked versions (with their hashes) to a temporary
# requirements file, and pip-audit checks exactly those versions.
# Extra arguments, like the --ignore-vuln list, are passed on to pip-audit.
set -euo pipefail

requirements="$(mktemp)"
trap 'rm -f "$requirements"' EXIT

uv export --locked --quiet --format requirements-txt --no-emit-project --output-file "$requirements"
uvx pip-audit@2.10.1 --disable-pip --requirement "$requirements" "$@"
