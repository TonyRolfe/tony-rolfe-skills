#!/usr/bin/env bash
# Run gh with an installation token in the child environment only.
# The token is not placed in argv. Human gh config is not consulted.
# Usage:
#   GITHUB_AGENT_ISOLATION=os-account GITHUB_AGENT_ENFORCED_ROLE=developer \
#   invoke-gh.sh --config /absolute/config.json -- api user

set -euo pipefail

config=""
mode="agent"
role=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    --config) config=$2; shift 2 ;;
    --mode) mode=$2; shift 2 ;;
    --role) role=$2; shift 2 ;;
    --) shift; break ;;
    *) echo "unexpected argument: $1" >&2; exit 2 ;;
  esac
done

if [[ -z "$config" || $# -lt 1 ]]; then
  echo "usage: invoke-gh.sh --config FILE [--mode agent|provisioning] [--role ROLE] -- gh ARGUMENTS" >&2
  exit 2
fi
if [[ "$mode" == "provisioning" && -z "$role" ]]; then
  echo "provisioning mode requires --role" >&2
  exit 2
fi

script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
export PYTHONPATH="${script_dir}/../python${PYTHONPATH:+:$PYTHONPATH}"

cli_args=(--config "$config" --mode "$mode")
if [[ "$mode" == "provisioning" ]]; then
  cli_args+=(--role "$role")
fi

exec python3 -m github_agent_auth "${cli_args[@]}" exec-gh -- "$@"
