#!/bin/bash
# Capture the console's SD card as an image without taking the card out.
# The menu is stopped and the root filesystem remounted read-only so the copy is consistent, then:
#   the first 4 MiB (MBR, U-Boot SPL and U-Boot, before partition 1 at sector 8192) with dd, and
#   partition 1 (ext4) with e2image -ra, which reads only used blocks and writes zeros for free space
#   (man e2image: "-r raw image", "-a include file data"; '-' sends the raw image to stdout),
#   compressed with zstd on the console and sent over SSH.
# Afterwards the root filesystem goes back to read-write and the menu restarts (also on any failure).
# Usage: capture.sh OUTDIR
set -euo pipefail
C=root@${CABINET:?set CABINET to the address of the cabinet}
OUT=$1
mkdir -p "$OUT"
# Put everything back on exit, including failures part-way (set up before anything is changed).
trap 'ssh -o BatchMode=yes $C "findmnt -no OPTIONS / | grep -q ^ro && mount -o remount,rw /; journalctl --flush; systemctl start syslog.socket rsyslog arcade-ui; echo restored: root \$(findmnt -no OPTIONS / | cut -d, -f1), menu \$(systemctl is-active arcade-ui)"' EXIT
# rsyslog and journald keep log files open for writing, which makes the read-only remount fail with "busy".
ssh -o BatchMode=yes $C 'if pgrep -x retroarch >/dev/null; then echo "a game is running"; exit 1; fi
  systemctl stop arcade-ui syslog.socket rsyslog
  journalctl --relinquish-var
  sync
  mount -o remount,ro / || { echo "still busy:"; fuser -vm / 2>&1 | head -30; exit 1; }
  findmnt -no OPTIONS / | grep -q "^ro" && echo "root is read-only"'
ssh -o BatchMode=yes $C 'fdisk -l /dev/mmcblk0; tune2fs -l /dev/mmcblk0p1; cat /sys/block/mmcblk0/device/cid' > "$OUT/card-info.txt"
grep -E "Filesystem state|features" "$OUT/card-info.txt"
ssh -o BatchMode=yes $C 'dd if=/dev/mmcblk0 bs=512 count=8192 status=none' > "$OUT/head.bin"
start=$(date +%s)
ssh -o BatchMode=yes $C 'e2image -ra /dev/mmcblk0p1 - | zstd -1 -q -T3' > "$OUT/p1.raw.zst"
echo "partition copied in $(( $(date +%s) - start )) s, $(stat -c %s "$OUT/p1.raw.zst") bytes compressed"
