#!/bin/bash
# BODLS patcher for ChromeOS (Linux) and Linux. In the Terminal, go to this folder and type:  bash patch_chromeos.sh
# (see READ ME.txt). It does exactly what the Windows and Mac patchers do, using Python 3.
DIR="$(cd "$(dirname "$0")" && pwd)" || exit 1
if ! command -v python3 >/dev/null 2>&1; then
  echo "The patcher needs Python 3. Install it with:  sudo apt install -y python3   then run this again."
  exit 1
fi
cd "$HOME" || cd /
python3 "$DIR/data/patch.py" "$@"
