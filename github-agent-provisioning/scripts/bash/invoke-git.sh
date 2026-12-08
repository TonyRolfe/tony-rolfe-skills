#!/usr/bin/env bash
# Run one Git command over HTTPS using the reference credential helper.
# Human token variables and SSH_AUTH_SOCK are removed from the child only.
# Usage:
#   GITHUB_AGENT_ENFORCED_ROLE=developer \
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

for argument in "$@"; do
  case "$argument" in
    git@*|ssh://*)
      echo "refusing a Git command that uses SSH; use HTTPS so the human SSH agent is not a fallback" >&2
      exit 6
      ;;
  esac
done

script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
helper="${script_dir}/git-credential-helper.sh"
case "$helper" in
  *" "*|*"'"*|*'!'*)
    echo "helper path contains characters that are unsafe in a Git credential helper string" >&2
    exit 2
    ;;
esac

export GITHUB_AGENT_CONFIG=$config
export GITHUB_AGENT_AUTH_MODE=$mode
if [[ -n "$role" ]]; then
  export GITHUB_AGENT_ROLE=$role
fi

exec env \
  -u GH_TOKEN \
  -u GITHUB_TOKEN \
  -u GH_ENTERPRISE_TOKEN \
  -u GITHUB_ENTERPRISE_TOKEN \
  -u GITHUB_APP_PRIVATE_KEY \
  -u GITHUB_PRIVATE_KEY \
  -u SSH_AUTH_SOCK \
  git \
  -c credential.helper= \
  -c "credential.helper=!${helper}" \
  -c credential.useHttpPath=false \
  "$@"
