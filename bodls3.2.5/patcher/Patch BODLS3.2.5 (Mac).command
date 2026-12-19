#!/bin/bash
# BODLS patcher for Mac: double-click this file.
DIR="$(cd "$(dirname "$0")" && pwd)" || exit 1
cd "$HOME" || cd /
/usr/bin/perl "$DIR/data/patch.pl"
echo
read -n 1 -s -r -p "Press any key to close this window."
echo
