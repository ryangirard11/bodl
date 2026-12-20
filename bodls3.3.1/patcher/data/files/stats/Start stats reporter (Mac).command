#!/bin/bash
# BODLS stats reporter (sends REPORT STATS games while it runs). Double-click this file on a Mac.
cd "$(dirname "$0")" || exit 1
printf '\033]0;BODLS stats reporter (sends REPORT STATS games while it runs).\007'
if ! python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 6) else 1)' >/dev/null 2>&1; then
  echo "The BODLS stats reporter needs Python 3, and this Mac doesn't have it yet."
  echo
  echo "Get it from https://www.python.org/downloads/macos/ (the big yellow Download button), install it,"
  echo "then double-click this file again. (If macOS just offered to install \"command line developer tools\","
  echo "clicking Install there works too.)"
  echo
  read -n 1 -s -r -p "Press any key to close this window."
  echo
  exit 1
fi
python3 report_stats.py 
echo
read -n 1 -s -r -p "Press any key to close this window."
echo
