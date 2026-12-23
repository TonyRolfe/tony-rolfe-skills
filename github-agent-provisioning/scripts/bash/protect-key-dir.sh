#!/usr/bin/env bash
# Create a directory for one GitHub App private key.
# Does not print, copy, or generate key material.
# Usage: protect-key-dir.sh /absolute/path/to/directory

set -euo pipefail

if [[ "${EUID:-$(id -u)}" -eq 0 && "${ALLOW_ROOT:-}" != "1" ]]; then
  echo "refusing to run as root; set ALLOW_ROOT=1 only for a deliberate service-account setup" >&2
  exit 2
fi

if [[ $# -ne 1 ]]; then
  echo "usage: protect-key-dir.sh /absolute/directory" >&2
  exit 2
fi

target=$1
if [[ "$target" != /* ]]; then
  echo "directory must be an absolute path" >&2
  exit 2
fi

umask 077
mkdir -p -- "$target"
chmod 700 -- "$target"
echo "directory is ready. Move the PEM into it and run: chmod 600 -- /absolute/path/to/key.pem" >&2
echo "This script did not read or write a private key." >&2
