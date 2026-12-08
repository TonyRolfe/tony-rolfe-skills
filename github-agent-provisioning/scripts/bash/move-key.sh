#!/usr/bin/env bash
# Move a downloaded PEM into a protected directory and restrict its mode.
# Refuses to print the file. Refuses to overwrite the destination.
# Usage: move-key.sh /path/to/download.pem /absolute/protected/app.pem

set -euo pipefail

if [[ "${EUID:-$(id -u)}" -eq 0 && "${ALLOW_ROOT:-}" != "1" ]]; then
  echo "refusing to run as root; set ALLOW_ROOT=1 only for a deliberate service-account setup" >&2
  exit 2
fi

if [[ $# -ne 2 ]]; then
  echo "usage: move-key.sh SOURCE DESTINATION" >&2
  exit 2
fi

source_path=$1
destination=$2

if [[ ! -f "$source_path" ]]; then
  echo "source file does not exist" >&2
  exit 2
fi
if [[ -e "$destination" ]]; then
  echo "destination already exists; refusing to overwrite" >&2
  exit 2
fi
if [[ "$destination" != /* ]]; then
  echo "destination must be an absolute path" >&2
  exit 2
fi

parent=$(dirname -- "$destination")
if [[ ! -d "$parent" ]]; then
  echo "destination directory does not exist; create it with protect-key-dir.sh first" >&2
  exit 2
fi

mv -- "$source_path" "$destination"
chmod 600 -- "$destination"
echo "moved the key and set mode 600. The key contents were not displayed." >&2
echo "Deleting the download does not guarantee removal from SSD or backup media." >&2
