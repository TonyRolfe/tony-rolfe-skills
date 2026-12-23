#!/usr/bin/env bash
# Invoke the reference authentication utility with a local PYTHONPATH.
# Usage: invoke-auth.sh --config /absolute/config.json --mode agent doctor

set -euo pipefail

script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
export PYTHONPATH="${script_dir}/../python${PYTHONPATH:+:$PYTHONPATH}"

if [[ "${EUID:-$(id -u)}" -eq 0 && "${ALLOW_ROOT:-}" != "1" ]]; then
  echo "refusing to run as root; set ALLOW_ROOT=1 to override" >&2
  exit 2
fi

exec python3 -m github_agent_auth "$@"
