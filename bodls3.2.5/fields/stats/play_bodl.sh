#!/bin/bash
# Play BODL on ChromeOS (Linux) or Linux: starts ScummVM on this BODL folder and the stats reporter together.
# The patcher adds "Play BODL" to the ChromeOS launcher; or type  bash play_bodl.sh  in this folder.
cd "$(dirname "$0")" || exit 1
if ! command -v python3 >/dev/null 2>&1; then
  echo "Play BODL needs Python 3. Install it with:  sudo apt install -y python3   then try again."
  read -n 1 -s -r -p "Press any key to close this window."; echo; exit 1
fi
python3 report_stats.py --play
echo
read -n 1 -s -r -p "Press any key to close this window."
echo
