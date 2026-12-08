#!/usr/bin/env bash
# Git credential helper. Reads GITHUB_AGENT_CONFIG and GITHUB_AGENT_AUTH_MODE.
# Role selection in agent mode comes only from GITHUB_AGENT_ENFORCED_ROLE.

set -euo pipefail

script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
export PYTHONPATH="${script_dir}/../python${PYTHONPATH:+:$PYTHONPATH}"

if [[ -z "${GITHUB_AGENT_CONFIG:-}" ]]; then
  echo "GITHUB_AGENT_CONFIG is not set" >&2
  exit 2
fi

mode=${GITHUB_AGENT_AUTH_MODE:-agent}
args=(--config "$GITHUB_AGENT_CONFIG" --mode "$mode")
if [[ "$mode" == "provisioning" ]]; then
  if [[ -z "${GITHUB_AGENT_ROLE:-}" ]]; then
    echo "provisioning mode requires GITHUB_AGENT_ROLE" >&2
    exit 2
  fi
  args+=(--role "$GITHUB_AGENT_ROLE")
fi

exec python3 -m github_agent_auth "${args[@]}" git-credential "$@"
