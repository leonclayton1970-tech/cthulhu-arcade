#!/bin/sh
# Usage: coldwatch.sh <outfile> <passes>. Waits for the card to be pulled and reinserted on the reader, sets it read-only,
# then reads the still-needed sector ranges <passes> times with large direct reads. Never writes to the card.
OUT=$1; N=$2
READER=${READER:?set READER to user@host of the machine with the card slot (it needs sudo without a password)}
ssh -o BatchMode=yes -o ServerAliveInterval=15 "$READER" "sudo -n sh -c \'
while [ -e /sys/block/mmcblk1 ]; do sleep 0.5; done; echo removed \$(date +%T) >&2
while [ ! -e /sys/block/mmcblk1 ]; do sleep 0.2; done; sleep 0.5
blockdev --setro /dev/mmcblk1; for p in 1 2 3; do [ -e /dev/mmcblk1p\$p ] && blockdev --setro /dev/mmcblk1p\$p; done
echo inserted \$(date +%T) ro=\$(cat /sys/block/mmcblk1/ro) >&2
for i in \$(seq 1 $N); do for r in 14018560:83456 15362048:134144 15514624:154112 115563008:81408 115776512:23040; do dd if=/dev/mmcblk1 bs=256K iflag=direct,skip_bytes,count_bytes skip=\${r%:*} count=\${r#*:} status=none; done; done
echo done \$(date +%T) >&2'" > "$OUT" 2> "$OUT.log"
cat "$OUT.log"; ls -l "$OUT"
