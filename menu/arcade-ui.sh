#!/bin/sh
# Menu loop: the launcher replaces itself with RetroArch when a game is chosen; when RetroArch quits, show the menu again.
while true; do
  /usr/bin/python3 /usr/local/lib/arcade/launcher.py
  sleep 1
done
