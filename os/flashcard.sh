#!/bin/sh
# Usage: flashcard.sh <image.xz already on the reader at ~/arcade/>. Writes it to the card in the reader's SD slot.
# Refuses unless the slot holds an SD card whose CID is NOT the old console card's, and the slot is not the reader's system disk.
IMG=$1
OLD_CID=${OLD_CID:?set OLD_CID to the CID of the failing card, so it can never be written}
READER=${READER:?set READER to user@host of the machine with the card slot (it needs sudo without a password)}
ssh -o BatchMode=yes "$READER" "sudo -n sh -c \'
set -e
D=/sys/block/mmcblk1/device
[ -e \$D ] || { echo no card in slot; exit 2; }
CID=\$(cat \$D/cid); echo card cid \$CID name \$(cat \$D/name) manfid \$(cat \$D/manfid) date \$(cat \$D/date) size \$(( \$(cat /sys/block/mmcblk1/size) / 2048 )) MiB type \$(cat \$D/type)
[ \"\$CID\" != $OLD_CID ] || { echo REFUSING: this is the old console card; exit 3; }
[ \"\$(cat \$D/type)\" = SD ] || { echo REFUSING: not an SD card; exit 4; }
findmnt -rno SOURCE / | grep -q mmcblk1 && { echo REFUSING: system disk; exit 5; }
for m in \$(findmnt -rno TARGET -S /dev/mmcblk1p1 2>/dev/null) \$(findmnt -rno TARGET -S /dev/mmcblk1p2 2>/dev/null); do umount \$m; done
blockdev --setrw /dev/mmcblk1
xz -dc arcade/$IMG | dd of=/dev/mmcblk1 bs=4M oflag=direct conv=fsync status=none
sync; N=\$(xz -dc arcade/$IMG | wc -c)
A=\$(xz -dc arcade/$IMG | sha256sum | cut -c1-64); B=\$(head -c \$N /dev/mmcblk1 | sha256sum | cut -c1-64)
echo image \$A; echo card  \$B; [ \$A = \$B ] && echo VERIFIED || { echo MISMATCH; exit 6; }
blockdev --flushbufs /dev/mmcblk1'"
