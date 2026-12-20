#!/bin/sh
# Usage: singlesec.sh <outfile> <passes>. Card already inserted: confirms it is read-only, then reads only the 14 stuck
# 512-byte sectors one at a time (single-sector direct reads), <passes> times. Never writes to the card.
OUT=$1; N=$2
READER=${READER:?set READER to user@host of the machine with the card slot (it needs sudo without a password)}
ssh -o BatchMode=yes "$READER" "sudo -n sh -c \'
blockdev --setro /dev/mmcblk1; for p in 1 2 3; do [ -e /dev/mmcblk1p\$p ] && blockdev --setro /dev/mmcblk1p\$p; done
[ \$(cat /sys/block/mmcblk1/ro) = 1 ] || exit 9; echo start \$(date +%T) ro=1 >&2
for i in \$(seq 1 $N); do for s in 27440 27441 30140 30141 30216 30217 30230 30231 30312 30313 225782 225783 226148 226149; do dd if=/dev/mmcblk1 bs=512 iflag=direct skip=\$s count=1 status=none; done; done
echo done \$(date +%T) >&2'" > "$OUT" 2> "$OUT.log"
cat "$OUT.log"; ls -l "$OUT"
