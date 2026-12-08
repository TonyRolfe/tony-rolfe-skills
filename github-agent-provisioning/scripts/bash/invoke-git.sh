#!/usr/bin/env bash
# Run one Git command over HTTPS using the reference credential helper.
# The Git config snapshot stays on a pipe. It is not written to disk.
# Usage:
#   GITHUB_AGENT_ISOLATION=os-account GITHUB_AGENT_ENFORCED_ROLE=developer \
#   invoke-git.sh --config /absolute/config.json -- git ls-remote https://git.example.invalid/example-org/example-repo.git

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
  echo "usage: invoke-git.sh --config FILE [--mode agent|provisioning] [--role ROLE] -- git ARGUMENTS" >&2
  exit 2
fi
if [[ "$mode" == "provisioning" && -z "$role" ]]; then
  echo "provisioning mode requires --role" >&2
  exit 2
fi

script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
helper="${script_dir}/git-credential-helper.sh"
export PYTHONPATH="${script_dir}/../python${PYTHONPATH:+:$PYTHONPATH}"

cli_args=(--config "$config" --mode "$mode")
if [[ "$mode" == "provisioning" ]]; then
  cli_args+=(--role "$role")
fi

# File descriptor 3 carries the config snapshot. stdin stays available for Git.
exec 3< <(git config --show-origin --get-regexp '^(url\..*\.(insteadof|pushinsteadof)|http\..*extraheader|remote\..*\.url)$' 2>/dev/null || true)
exec python3 -m github_agent_auth "${cli_args[@]}" exec-git \
  --snapshot-fd 3 --helper "$helper" -- "$@"
